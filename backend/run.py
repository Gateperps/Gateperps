import sys, os
sys.path.insert(0, os.path.dirname(__file__))
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

from app.config import Config
from app.utils.logger import get_logger
logger = get_logger("gateperps")

if __name__ == "__main__":
    try: Config.validate()
    except ValueError as e:
        logger.error(f"Config error: {e}"); sys.exit(1)
    from app import create_app
    from app.services.registry import gateway, defense
    app = create_app(Config)
    # Start the background gate-evaluation loop
    gateway.start_loop()
    logger.info(f"Starting Gateperps on port {Config.PORT}")
    logger.info(f"Gate eval interval: {Config.GATE_EVAL_INTERVAL}s")
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG, use_reloader=False)
