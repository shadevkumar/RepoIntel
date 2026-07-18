"""Typed services created once by the FastAPI lifespan.

Routes receive these objects through dependency functions rather than reaching into
``app.state`` directly. The composition root in :mod:`repointel_api.main` owns their
construction and shutdown.
"""

from dataclasses import dataclass

from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.application.investigations import InvestigationService
from repointel_api.application.voice import VoiceConversationAdapter, VoiceSessionService
from repointel_api.infrastructure.database import Database


@dataclass(frozen=True, slots=True)
class ApplicationResources:
    """Long-lived resources shared by HTTP requests during one app lifespan."""

    database: Database
    analysis_jobs: AnalysisJobService
    investigations: InvestigationService
    voice_sessions: VoiceSessionService
    voice_conversation: VoiceConversationAdapter
