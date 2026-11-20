from agents.guardian.agent import Guardian

from intelligence.llm.ollama_client import OllamaClient
from intelligence.prompts.oracle import PROMPT_VERSION

from backend.app.schemas.diagnosis import Diagnosis
from backend.app.core.logging import get_logger

class Oracle:

    name = "ORACLE"

    def __init__(self, llm: OllamaClient):

        self.llm = llm

        self.guardian = Guardian()

        self.logger = get_logger(self.name)


    @staticmethod
    def validate_evidence(
        diagnosis: Diagnosis,
        context: dict
    ):

        allowed_ids = {
            item["evidence_id"]
            for item in context["evidence"]
        }

        for hypothesis in diagnosis.hypotheses:

            for evidence_id in hypothesis.evidence_ids:

                if evidence_id not in allowed_ids:

                    raise ValueError(
                        "Diagnosis references unknown evidence"
                    )


    def analyze(
        self,
        event: dict,
        metrics: list[dict],
        log_counts: list[dict]
    ) -> tuple[dict, dict]:

        context = self.guardian.prepare_context(
            event,
            metrics,
            log_counts
        )

        self.logger.info(
            "diagnosis_started",
            event_id=event["id"],
            evidence_count=len(context["evidence"])
        )

        diagnosis = self.llm.diagnose(context)

        self.validate_evidence(
            diagnosis,
            context
        )

        result = diagnosis.model_dump(
            mode="json"
        )

        # Una política determinista tiene prioridad
        # sobre cualquier decisión del modelo.
        result["requires_human_review"] = True

        result["prompt_version"] = PROMPT_VERSION

        result["autonomy_level"] = 1

        self.logger.info(
            "diagnosis_validated",
            event_id=event["id"],
            hypotheses=len(diagnosis.hypotheses)
        )

        return context, result
