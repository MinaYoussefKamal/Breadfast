import app as cafeteria

def before_scenario(context, scenario):
    context._old_db = cafeteria.DB_PATH
    import tempfile
    from pathlib import Path
    context._tmp = tempfile.TemporaryDirectory()
    cafeteria.DB_PATH = Path(context._tmp.name) / 'bdd.sqlite'
    cafeteria.init_db()
    context.client = cafeteria.app.test_client()

def after_scenario(context, scenario):
    cafeteria.DB_PATH = context._old_db
    context._tmp.cleanup()
