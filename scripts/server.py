import asyncio
from pathlib import Path
import logging
import argparse
import uvicorn
from cmdr.fastapi.app import CmdrServer


async def main():
    parser = argparse.ArgumentParser(
        description="CMDR Server",
    )

    default_db = Path(__file__).parent.parent / "example_dbs" / "task_db.sqlite"
    parser.add_argument(
        '-d', '--db',
        type=Path,
        default=default_db,
        help=f'Path to kboard db file (default: {default_db})'
    )
    server = CmdrServer(default_db.parent, default_db.name)
    config = uvicorn.Config(
        server.app,
        host='0.0.0.0',
        port=8080,
        log_level=logging.WARNING
    )
    
    server = uvicorn.Server(config)
    await server.serve()
    

if __name__ == "__main__":
    asyncio.run(main())
