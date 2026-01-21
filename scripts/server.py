import asyncio
import logging
import uvicorn
from cmdr.fastapi.app import app


async def main():
    config = uvicorn.Config(
        app,
        host='0.0.0.0',
        port=8080,
        log_level=logging.WARNING
    )
    
    server = uvicorn.Server(config)
    await server.serve()
    

if __name__ == "__main__":
    asyncio.run(main())
