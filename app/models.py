"""Pydantic schemas for the finance data catalog (single source of truth)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AuthLevel = Literal["no-auth", "user-agent", "free-key", "freemium", "paid"]
LicenseType = Literal[
    "public-domain",
    "open-data",
    "academic-research",
    "personal-non-commercial",
    "commercial-restricted",
    "",
]
RedistributionType = Literal[
    "allowed",
    "with-attribution",
    "no-redistribution",
    "",
]


class CatalogMeta(BaseModel):
    title: str
    description: str
    maintainer: str
    maintainer_url: str
    repo_url: str
    last_verified: str
    agent_rules: list[str] = Field(default_factory=list)


class RoutingEntry(BaseModel):
    need: str
    source: str
    region: str
    auth: str
    r: str = "—"
    python: str = "—"
    mcp: str = "—"


class EndpointItem(BaseModel):
    label: str
    url: str
    notes: str = ""


class AccessMethods(BaseModel):
    r: list[str] = Field(default_factory=list)
    python: list[str] = Field(default_factory=list)
    mcp: list[str] = Field(default_factory=list)
    direct: list[str] = Field(default_factory=list)


class SourceExamples(BaseModel):
    python: str = ""
    r: str = ""
    mcp: str = ""


class DataSource(BaseModel):
    id: str
    name: str
    region: list[str]
    auth: AuthLevel
    auth_note: str = ""
    msperlin: bool = False
    summary: str
    coverage: str = ""
    portal_url: str = ""
    endpoints: list[EndpointItem] = Field(default_factory=list)
    access: AccessMethods = Field(default_factory=AccessMethods)
    examples: SourceExamples = Field(default_factory=SourceExamples)
    key_series: list[str] = Field(default_factory=list)
    gotchas: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    frequency: list[str] = Field(default_factory=list)
    survivorship_bias_free: bool | None = None
    point_in_time: bool | None = None
    history_start: int | None = None
    citation_bibtex: str = ""
    license: LicenseType = ""
    redistribution: RedistributionType = ""
    license_note: str = ""
    health_check_url: str = ""
    added_date: str = ""


class Topic(BaseModel):
    order: int
    slug: str
    title: str
    description: str
    notes: list[str] = Field(default_factory=list)
    sources: list[DataSource] = Field(default_factory=list)


class McpServerEntry(BaseModel):
    name: str
    region: list[str]
    auth: AuthLevel
    msperlin: bool = False
    install: str
    url: str = ""
    coverage: str
    slug: str = ""
    transport: Literal["stdio", "http", "sse", ""] = ""
    endpoint_url: str = ""
    command: str = ""
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    source_ids: list[str] = Field(default_factory=list)


class DataTypeConcept(BaseModel):
    slug: str
    title: str
    tagline: str
    frequency: str
    what_it_is: str
    variables: list[str] = Field(default_factory=list)
    research_uses: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    topic_slug: str = ""


class ResearchDesignConcept(BaseModel):
    name: str
    core_question: str
    typical_methods: str
    data_needed: list[str] = Field(default_factory=list)
    example: str


class DataHygieneRule(BaseModel):
    title: str
    explanation: str


class IdentifierCrosswalk(BaseModel):
    region: str
    from_id: str
    to_id: str
    bridge_source: str
    bridge_source_id: str = ""
    auth: str = "no-auth"
    notes: str = ""
    example_code: str = ""


class ConceptsGuide(BaseModel):
    title: str = "Concepts: Data Types & Empirical Research Guide"
    subtitle: str = ""
    intro: str = ""
    data_types: list[DataTypeConcept] = Field(default_factory=list)
    research_designs: list[ResearchDesignConcept] = Field(default_factory=list)
    hygiene_rules: list[DataHygieneRule] = Field(default_factory=list)
    crosswalks: list[IdentifierCrosswalk] = Field(default_factory=list)


class TutorialLink(BaseModel):
    label: str
    url: str


class TutorialStep(BaseModel):
    title: str
    explanation: str
    links: list[TutorialLink] = Field(default_factory=list)
    code: str = ""
    lang: str = ""


class Tutorial(BaseModel):
    slug: str
    title: str
    audience: str = ""
    summary: str
    steps: list[TutorialStep] = Field(default_factory=list)
    tips: list[str] = Field(default_factory=list)


class TutorialsGuide(BaseModel):
    title: str = "Beginner Tutorials: Python, R & AI Agents (MCP)"
    subtitle: str = ""
    tutorials: list[Tutorial] = Field(default_factory=list)


class Recipe(BaseModel):
    slug: str
    title: str
    region: list[str] = Field(default_factory=list)
    difficulty: str = "Intermediate"
    summary: str
    question: str = ""
    sources: list[str] = Field(default_factory=list)
    join_keys: list[str] = Field(default_factory=list)
    python: str = ""
    r: str = ""
    agent_prompt: str = ""
    pitfalls: list[str] = Field(default_factory=list)


class RecipesGuide(BaseModel):
    title: str = "Research Recipes: Multi-Source Workflows"
    subtitle: str = ""
    recipes: list[Recipe] = Field(default_factory=list)


class Catalog(BaseModel):
    meta: CatalogMeta
    routing: list[RoutingEntry]
    topics: list[Topic]
    concepts: ConceptsGuide = Field(default_factory=ConceptsGuide)
    tutorials: TutorialsGuide = Field(default_factory=TutorialsGuide)
    recipes: RecipesGuide = Field(default_factory=RecipesGuide)
    mcp_servers: list[McpServerEntry]
