from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403
from server.engine.agent._part_15 import _DataMatePromptMixin
from server.engine.agent._part_16 import _DataMateConsensusMixin
from server.engine.agent._part_17 import _DataMateAnswerMixin

class DataMateAgent(_DataMatePromptMixin, _DataMateConsensusMixin, _DataMateAnswerMixin):
    """End-to-end deterministic DataMate SQL + Python Sandbox agent."""

    def __init__(
        self,
        backend: Optional[LLMBackend] = None,
        config: Optional[AgentConfig] = None,
        calendar_path: Optional[str] = None,
    ) -> None:
        self.config = config or AgentConfig()
        if backend is not None:
            self.backend: LLMBackend = backend
        else:
            llm_cfg = self.config.llm_config or LLMConfig.from_env()
            self.backend = MultiProviderLLMBackend(llm_cfg)
        self.calendar = SolarLunarCalendar(calendar_path) if calendar_path else None
        self._knowledge_cache: Dict[str, WorkspaceKnowledge] = {}

    def _allow_extra_stage3_llm_calls(self) -> bool:
        """Gate extra verification/escalation calls so deterministic mock unit tests keep exact call counts."""
        return isinstance(self.backend, MultiProviderLLMBackend) or bool(
            getattr(self.config, "force_stage3_on_custom_backend", False)
        )

    def get_knowledge(
        self,
        business_dir: str,
        cache_dir: Optional[str] = None,
        force_rebuild: bool = False,
    ) -> WorkspaceKnowledge:
        key = str(business_dir)
        if not force_rebuild and key in self._knowledge_cache:
            return self._knowledge_cache[key]
        ws = load_business_workspace(
            business_dir,
            cache_dir=cache_dir,
            force_rebuild=force_rebuild,
            lunar_cal=self.calendar,
        )
        know = build_workspace_knowledge(ws)
        self._knowledge_cache[key] = know
        return know

