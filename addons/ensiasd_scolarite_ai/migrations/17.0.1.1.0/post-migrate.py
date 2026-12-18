def migrate(cr, version):
    cr.execute("""
        INSERT INTO ensiasd_module_track_rel (module_id, track_id)
        SELECT id, filiere_id FROM ensiasd_module WHERE filiere_id IS NOT NULL
        ON CONFLICT DO NOTHING
    """)
    cr.execute("ALTER TABLE ensiasd_module ALTER COLUMN filiere_id DROP NOT NULL")
