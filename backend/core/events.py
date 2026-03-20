"""Kareem AI - Startup/Shutdown events"""
import logging
logger = logging.getLogger(__name__)

async def startup_event():
    logger.info("Kareem AI startup complete")

async def shutdown_event():
    logger.info("Kareem AI shutdown complete")
