import asyncio
from pathlib import Path
import logging
import argparse
import uvicorn
import json
from cmdr.fastapi.app import CmdrServer


async def main():
    parser = argparse.ArgumentParser(
        description="CMDR Server",
    )

    default_config = Path(__file__).parent.parent / "example_dbs" / "config.json"
    parser.add_argument(
        '-c', '--config',
        type=Path,
        default=default_config,
        help=f'Path to config file (default: {default_config})'
    )
    args = parser.parse_args()
    with open(args.config) as f:
        config = json.load(f)

    assert "databases" in config
    assert isinstance(config['databases'], dict)
    for name, path_str in config['databases'].items():
        if path_str.startswith('/'):
            path = Path(path_str)
        elif path_str.startswith('./'):
            path = args.config.parent / path_str
        else:
            raise Exception(f"cannot figure out path string {path_str}")
        assert path.exists()
        config['databases'][name] = path
    
    server = CmdrServer(config)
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
