import base64
import io
import json
import os
import re
import urllib.error
import urllib.request
from collections import Counter

from markupsafe import Markup

from odoo import api, fields, models
from odoo.exceptions import UserError


def _extract_text_from_binary(raw_bytes: bytes, filename: str) -> str:
    """Extract plain text from TXT, MD, or PDF course materials."""
    fname = (filename or "").lower()
    if fname.endswith(".pdf"):
        try:
            try:
                from pypdf import PdfReader
                return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(raw_bytes)).pages).strip()
            except ImportError:
                from PyPDF2 import PdfFileReader
                reader = PdfFileReader(io.BytesIO(raw_bytes), strict=False)
                return "\n".join(reader.getPage(i).extractText() for i in range(reader.getNumPages())).strip()
        except Exception as exc:
            raise UserError("PDF illisible ou protégé. Fournissez une version texte.") from exc
    if not fname.endswith((".txt", ".md")):
        raise UserError("Utilisez un PDF, un fichier TXT ou Markdown.")
    return raw_bytes.decode("utf-8", errors="replace").strip()


_STOPWORDS = {
    "le", "la", "les", "de", "du", "des", "un", "une", "et", "en", "à", "au", "aux", "ou", "où",
    "pour", "par", "dans", "sur", "avec", "est", "sont", "qui", "que", "ce", "cette", "ces", "se",
    "son", "sa", "ses", "leur", "leurs", "il", "elle", "ils", "elles", "on", "plus", "mais", "pas",
    "comme", "entre", "tout", "tous", "aussi", "très", "être", "avoir", "peut", "doit", "chaque",
    "the", "and", "of", "to", "in", "is", "are", "for", "with", "on", "that", "this",
}
# Mots-indices (méthode d'Edmundson) signalant une phrase de synthèse
_CUE_RE = re.compile(r"(à retenir|en résumé|en conclusion|pour conclure|en bref)", re.IGNORECASE)
_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9\-]+")
# Termes techniques : acronymes (AES, TF-IDF) ou termes contenant un chiffre (SHA-256)
_TERM_RE = re.compile(r"\b(?:[A-Z][A-Z0-9]+(?:-[A-Z0-9]+)*|[A-Za-z]+-?\d+)\b")


def _split_sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", flat) if len(s.strip()) > 25]


def _split_paragraphs(text: str) -> list[list[str]]:
    """Découpe en paragraphes (listes de phrases) et écarte les titres isolés."""
    paragraphs = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) == 1 and len(lines[0]) < 120 and not re.search(r"[.!?]$", lines[0]):
            continue  # titre de chapitre ou de section
        sentences = _split_sentences(" ".join(lines))
        if sentences:
            paragraphs.append(sentences)
    if len(paragraphs) == 1 and len(paragraphs[0]) > 6:
        # Texte sans structure (ex. PDF extrait) : pseudo-paragraphes de 3 phrases
        sents = paragraphs[0]
        paragraphs = [sents[i:i + 3] for i in range(0, len(sents), 3)]
    return paragraphs


def _textrank(sentences):
    """Cosine similarity graph, PageRank with damping and dangling-node redistribution."""
    n = len(sentences)
    edges = [[] for _ in sentences]
    for i, words in enumerate(sentences):
        for j in range(i):
            overlap = len(words & sentences[j])
            if overlap:
                weight = overlap / (len(words) * len(sentences[j])) ** 0.5
                edges[i].append((j, weight))
                edges[j].append((i, weight))
    totals = [sum(w for _, w in row) for row in edges]
    scores = [1 / n] * n
    for _ in range(30):
        dangling = sum(scores[i] for i in range(n) if not totals[i])
        base = (0.15 + 0.85 * dangling) / n
        updated = [base + 0.85 * sum(scores[j] * w / totals[j] for j, w in row) for row in edges]
        if sum(abs(a - b) for a, b in zip(scores, updated)) < 1e-6:
            return updated
        scores = updated
    return scores


def _extractive_fallback_summary(text: str, max_sentences: int | None = None) -> str:
    """Résumé extractif déterministe (méthode d'Edmundson) utilisé sans clé d'API LLM.

    Score d'une phrase = 45 % TextRank + 55 % fréquence des mots pleins (TF) + bonus termes techniques rares
    + bonus de position (1re phrase du paragraphe) + mots-indices (« À retenir »).
    La sélection garde la meilleure phrase de chaque paragraphe pour couvrir tout le cours.
    """
    paragraphs = _split_paragraphs(text)
    flat = [(p_idx, s_idx, s) for p_idx, para in enumerate(paragraphs) for s_idx, s in enumerate(para)]
    if not flat:
        return text[:600]
    if max_sentences is None:
        max_sentences = min(max(len(paragraphs), 4), 8)
    if len(flat) <= max_sentences:
        return "Points clés extraits automatiquement :\n" + "\n".join(f"• {s}" for _, _, s in flat)

    def content_words(s: str) -> list[str]:
        return [w.lower() for w in _WORD_RE.findall(s) if len(w) > 2 and w.lower() not in _STOPWORDS]

    freq = Counter(w for _, _, s in flat for w in set(content_words(s)))
    term_df = Counter(t for _, _, s in flat for t in set(_TERM_RE.findall(s)))

    scored = []
    for order, (p_idx, s_idx, sent) in enumerate(flat):
        words = set(content_words(sent))
        tf = sum(freq[w] for w in words) / ((len(words) + 1) ** 0.5)
        rare_terms = [t for t in set(_TERM_RE.findall(sent)) if term_df[t] <= 2]
        scored.append({
            "order": order, "para": p_idx, "text": sent, "tf": tf,
            "bonus": min(0.15 * len(rare_terms), 0.45) + (0.2 if s_idx == 0 else 0.0),
            "cue": bool(_CUE_RE.search(sent)),
        })
    ranks = _textrank([set(content_words(item["text"])) for item in scored])
    max_rank = max(ranks)
    max_tf = max(item["tf"] for item in scored) or 1.0
    for item in scored:
        item["score"] = 0.55 * item["tf"] / max_tf + 0.45 * ranks[item["order"]] / max_rank + item["bonus"]

    chosen = {item["order"] for item in scored if item["cue"]}
    # 1) meilleure phrase de chaque paragraphe (couverture), par score décroissant
    best_per_para = {}
    for item in scored:
        if item["para"] not in best_per_para or item["score"] > best_per_para[item["para"]]["score"]:
            best_per_para[item["para"]] = item
    covered = {scored[o]["para"] for o in chosen}
    for item in sorted(best_per_para.values(), key=lambda x: x["score"], reverse=True):
        if len(chosen) >= max_sentences:
            break
        if item["para"] not in covered:
            chosen.add(item["order"])
            covered.add(item["para"])
    # 2) compléter par score global
    for item in sorted(scored, key=lambda x: x["score"], reverse=True):
        if len(chosen) >= max_sentences:
            break
        chosen.add(item["order"])

    selected = [scored[o] for o in sorted(chosen)]
    points = [f"• {item['text']}" for item in selected if not item["cue"]]
    retenir = [f"• {item['text']}" for item in selected if item["cue"]]
    out = "Points clés extraits automatiquement :\n" + "\n".join(points)
    if retenir:
        out += "\n\nÀ retenir :\n" + "\n".join(retenir)
    return out


def summarize_course_text(text: str, module_name: str, title: str) -> tuple[str, str]:
    """Summarize course text using Gemini API, OpenAI-compatible API, or local extractive fallback."""
    trimmed = text[:18000]
    prompt = (
        f"Tu es un assistant pédagogique à l'ENSIASD Taroudant. "
        f"Résume ce support du module '{module_name}' intitulé '{title}' en français structuré : "
        f"1) Objectifs du cours, 2) Concepts clés, 3) Points à retenir pour l'examen.\n\n"
        f"Contenu :\n{trimmed}"
    )

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={gemini_key}"
        )
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                summary = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                return summary, "Gemini 2.0 Flash (API)"
        except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
            pass

    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if openai_key:
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model_name = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        payload = json.dumps(
            {
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                summary = data["choices"][0]["message"]["content"].strip()
                return summary, f"LLM API ({model_name})"
        except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
            pass

    return _extractive_fallback_summary(trimmed), "TextRank local + fréquence et indices"


class EnsiasdCourseMaterial(models.Model):
    _name = "ensiasd.course.material"
    _description = "Support de cours & Résumé IA"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(string="Titre du chapitre / support", required=True, tracking=True)
    module_id = fields.Many2one("ensiasd.module", string="Module", required=True, tracking=True)
    filiere_ids = fields.Many2many(related="module_id.filiere_ids", string="Filières")
    professor_id = fields.Many2one("ensiasd.professor", string="Professeur", required=True, tracking=True)
    attachment_file = fields.Binary(string="Fichier support (PDF / TXT)")
    attachment_filename = fields.Char(string="Nom du fichier")
    raw_text = fields.Text(string="Contenu texte du cours (optionnel si fichier fourni)")

    ai_summary = fields.Text(string="Résumé généré par IA", tracking=True)
    ai_model_used = fields.Char(string="Modèle IA utilisé", readonly=True)
    summary_generated_at = fields.Datetime(string="Date génération", readonly=True)
    state = fields.Selection(
        [("draft", "Brouillon"), ("summarized", "Résumé généré"), ("published", "Publié aux étudiants")],
        string="Statut",
        default="draft",
        tracking=True,
    )

    @api.constrains("professor_id", "module_id")
    def _check_author(self):
        for rec in self:
            if rec.professor_id not in rec.module_id.professor_ids:
                raise UserError("Choisissez un professeur affecté au module.")
            if not self.env.user.has_group("ensiasd_scolarite_ai.group_ensiasd_admin") and rec.professor_id.user_id != self.env.user:
                raise UserError("Vous ne pouvez gérer que vos propres supports.")

    def write(self, vals):
        if {"raw_text", "attachment_file", "attachment_filename", "module_id"} & vals.keys():
            vals = dict(vals, state="draft", ai_summary=False, ai_model_used=False, summary_generated_at=False)
        return super().write(vals)

    @api.constrains("state", "ai_summary", "summary_generated_at")
    def _check_publication(self):
        for rec in self:
            if rec.state != "draft" and not (rec.summary_generated_at and (rec.ai_summary or "").strip()):
                raise UserError("Générez un résumé avant de le publier.")

    def _get_source_text(self) -> str:
        self.ensure_one()
        if self.raw_text and self.raw_text.strip():
            return self.raw_text.strip()
        if self.attachment_file:
            raw_bytes = base64.b64decode(self.attachment_file)
            return _extract_text_from_binary(raw_bytes, self.attachment_filename or "")
        return ""

    def action_generate_ai_summary(self):
        """Action bouton Odoo : extrait le texte du support et génère le résumé IA."""
        self.check_access_rights("write")
        self.check_access_rule("write")
        for rec in self:
            source_text = rec._get_source_text()
            if not source_text or len(source_text) < 30:
                raise UserError(
                    "Veuillez déposer un fichier support lisible (PDF/TXT) ou saisir au moins 30 caractères de contenu."
                )
            summary, model_label = summarize_course_text(source_text, rec.module_id.name, rec.name)
            rec.write(
                {
                    "ai_summary": summary,
                    "ai_model_used": model_label,
                    "summary_generated_at": fields.Datetime.now(),
                    "state": "summarized",
                }
            )
            rec.message_post(body=Markup("Résumé IA généré avec succès via <b>%s</b>.") % model_label)
        return True

    def action_publish_summary(self):
        for rec in self:
            if not rec.ai_summary:
                raise UserError("Générez d'abord le résumé IA avant de publier.")
            rec.state = "published"
            rec.message_post(body="Le résumé du cours est maintenant visible par les étudiants.")
        return True
