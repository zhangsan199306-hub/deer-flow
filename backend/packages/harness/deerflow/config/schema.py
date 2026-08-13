"""Pydantic models for DeerFlow config.yaml (no database field required)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    title: str = "DeerFlow"
    port: int = 8001
    default_user_id: str = "local"


class ModelConfig(BaseModel):
    name: str
    display_name: str | None = None
    use: str = "langchain_openai:ChatOpenAI"
    model: str
    api_key: str | None = None
    base_url: str | None = None
    supports_thinking: bool = False
    supports_vision: bool = False
    temperature: float = 0.7
    max_tokens: int | None = None

    model_config = {"extra": "allow"}


class ReadBeforeWriteConfig(BaseModel):
    enabled: bool = True


class SandboxConfig(BaseModel):
    use: str = "deerflow.sandbox.local:LocalSandboxProvider"
    timeout_seconds: int = 120
    read_before_write: ReadBeforeWriteConfig = Field(default_factory=ReadBeforeWriteConfig)


class SubagentsConfig(BaseModel):
    max_concurrent_subagents: int = 3
    max_total_per_run: int = 6
    # Alias used by some docs / middleware
    max_concurrent: int | None = None
    max_total: int | None = None

    def resolved_max_concurrent(self) -> int:
        return self.max_concurrent if self.max_concurrent is not None else self.max_concurrent_subagents

    def resolved_max_total(self) -> int:
        return self.max_total if self.max_total is not None else self.max_total_per_run


class SkillsConfig(BaseModel):
    paths: list[str] = Field(default_factory=lambda: ["skills/public", "skills/custom"])
    enabled: bool = True


class MemoryConfig(BaseModel):
    enabled: bool = True
    max_facts: int = 200
    injection_token_budget: int = 2000
    extract_after_turns: bool = True


class ToolBudgetsConfig(BaseModel):
    max_tool_result_chars: int = 32000
    max_bash_output_chars: int = 20000


class SummarizationConfig(BaseModel):
    enabled: bool = True
    trigger_token_count: int = 32000


class TokenBudgetConfig(BaseModel):
    enabled: bool = True
    max_tokens_per_run: int = 200000


class LoopDetectionConfig(BaseModel):
    enabled: bool = True


class ClarificationsConfig(BaseModel):
    enabled: bool = True


class ToolSearchConfig(BaseModel):
    enabled: bool = False
    auto_promote_top_k: int = 3


class LoggingEnhanceConfig(BaseModel):
    enabled: bool = False


class LoggingConfig(BaseModel):
    enhance: LoggingEnhanceConfig = Field(default_factory=LoggingEnhanceConfig)


class DeerFlowConfig(BaseModel):
    """Root config schema. Database is intentionally omitted for this edition."""

    app: AppConfig = Field(default_factory=AppConfig)
    models: list[ModelConfig] = Field(default_factory=list)
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)
    subagents: SubagentsConfig = Field(default_factory=SubagentsConfig)
    skills: SkillsConfig = Field(default_factory=SkillsConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    tool_budgets: ToolBudgetsConfig = Field(default_factory=ToolBudgetsConfig)
    summarization: SummarizationConfig = Field(default_factory=SummarizationConfig)
    token_budget: TokenBudgetConfig = Field(default_factory=TokenBudgetConfig)
    loop_detection: LoopDetectionConfig = Field(default_factory=LoopDetectionConfig)
    clarifications: ClarificationsConfig = Field(default_factory=ClarificationsConfig)
    tool_search: ToolSearchConfig = Field(default_factory=ToolSearchConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    model_config = {"extra": "allow"}
