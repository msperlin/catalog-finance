"""Pydantic schemas for the finance data catalog (single source of truth)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AuthLevel = Literal["no-auth", "user-agent", "free-key", "freemium"]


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
    key_series: list[str] = Field(default_factory=list)
    gotchas: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class Topic(BaseModel):
    order: int
    slug: str
    title: str
    description: str
    notes: list[str] = Field(default_factory=list)
    sources: list[DataSource] = Field(default_factory=list)


class CrosswalkEntry(BaseModel):
    mapping: str
    method: str


class McpServerEntry(BaseModel):
    name: str
    region: list[str]
    auth: AuthLevel
    msperlin: bool = False
    install: str
    url: str = ""
    coverage: str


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


class ConceptsGuide(BaseModel):
    title: str = "Concepts: Data Types & Empirical Research Guide"
    subtitle: str = ""
    intro: str = ""
    data_types: list[DataTypeConcept] = Field(default_factory=list)
    research_designs: list[ResearchDesignConcept] = Field(default_factory=list)
    hygiene_rules: list[DataHygieneRule] = Field(default_factory=list)


class Catalog(BaseModel):
    meta: CatalogMeta
    routing: list[RoutingEntry]
    topics: list[Topic]
    concepts: ConceptsGuide = Field(default_factory=ConceptsGuide)
    crosswalk: list[CrosswalkEntry]
    mcp_servers: list[McpServerEntry]
