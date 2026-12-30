"""Generated from https://www.booktranslate.ai/developers/openapi.json"""
from typing import Literal
from pydantic import BaseModel, ConfigDict

class Response(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, hide_input_in_errors=True)


class Error(Response):
    code: str
    message: str
    request_id: str


class Balance(Response):
    available_cents: int
    character_credits: int


class Upload(Response):
    upload_token: str
    put_url: str
    put_headers: dict[str, str]
    expires_at: str


class Quote(Response):
    quote_token: str
    amount_cents: int
    character_credits_used: int
    expires_at: str
    review_reasons: list[str]
    source_language: str
    character_count: int
    paragraph_count: int


class Book(Response):
    id: str
    state: Literal['canceled', 'unpaid', 'held', 'checking', 'ready', 'manual-analysis', 'analysis-failed', 'paused-check', 'translating', 'paused', 'start', 'preparing']
    state_label: str
    state_description: str
    action_required: Literal['review_glossary', 'start_translation', 'resume_translation', 'complete_payment', 'generate_analysis', 'contact_support'] | None
    tier: Literal['lite', 'full']
    current_pass: int
    total_passes: int
    completed_paragraphs: int
    paragraph_count: int
    holds: list[str]
    analysis_available: bool
    download_ready: bool


class AnalysisThematicCore(Response):
    central_question: str
    central_argument: str


class AnalysisVoiceCheatSheet(Response):
    do: list[str]
    dont: list[str]


class AnalysisGlossary(Response):
    original: str
    target: str


class AnalysisSection(Response):
    section_title: str | None = None
    scope_description: str | None = None
    instruction: str
    paragraph_start_index: int
    paragraph_end_index: int


class RefinedChapter(Response):
    original_chapter_index: int
    original_chapter_start: int
    original_chapter_end: int
    chapter_specific_fingerprint: str | None = None
    refined_sections: list[AnalysisSection]
    incomplete_attempts: int | None = None


class Analysis(Response):
    project_id: str
    status: Literal['pending', 'generating_analysis', 'refining_chapters', 'analysis_complete', 'failed']
    global_custom_instructions: str | None
    authorial_stylistic_fingerprint: str | None
    thematic_core: AnalysisThematicCore | None
    voice_cheat_sheet: AnalysisVoiceCheatSheet | None
    glossary: list[AnalysisGlossary]
    scoped_custom_instructions: list[AnalysisSection]
    refined_chapter_instructions: list[RefinedChapter]
    analyzed_at: str
    updated_at: str | None


class ActiveTerm(Response):
    id: str
    term: str
    translation: str


class GlossarySuggestion(Response):
    original: str
    target: str
    active: bool
    active_translation: str | None


class Glossary(Response):
    active: list[ActiveTerm]
    suggestions: list[GlossarySuggestion]


class SavedTerms(Response):
    saved: list[ActiveTerm]


class RemovedTerms(Response):
    removed: list[ActiveTerm]


class AutoStart(Response):
    auto_start: bool
    glossary_review: Literal['legacy', 'pending', 'reviewing', 'paused', 'complete', 'skipped']
    can_start_manually: bool
