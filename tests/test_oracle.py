
import json

import pytest
import httpx

from agents.oracle.agent import Oracle

from backend.app.schemas.diagnosis import Diagnosis

from intelligence.llm.ollama_client import OllamaClient


def example_response():

    return {
        "summary": "Elevado consumo de CPU",

        "severity": "CRITICAL",

        "hypotheses": [
            {
                "cause": "Carga elevada de trabajo",

                "confidence": "medium",

                "evidence_ids": ["E-1"]
            }
        ],

        "recommendations": [
            "Consultar el consumo por proceso"
        ],

        "missing_evidence": [
            "Lista de procesos activos"
        ],

        "requires_human_review": True
    }


def test_valid_diagnosis():

    result = Diagnosis.model_validate(
        example_response()
    )

    assert result.severity == "CRITICAL"

    assert len(result.hypotheses) == 1


def test_valid_evidence():

    diagnosis = Diagnosis.model_validate(
        example_response()
    )

    context = {
        "evidence": [
            {"evidence_id": "E-1"}
        ]
    }

    Oracle.validate_evidence(
        diagnosis,
        context
    )


def test_unknown_evidence():

    diagnosis = Diagnosis.model_validate(
        example_response()
    )

    context = {
        "evidence": [
            {"evidence_id": "E-999"}
        ]
    }

    with pytest.raises(ValueError):

        Oracle.validate_evidence(
            diagnosis,
            context
        )


def test_invalid_response():

    response = example_response()

    response["severity"] = "UNKNOWN_LEVEL"

    with pytest.raises(ValueError):

        Diagnosis.model_validate(response)


def test_unexpected_action_field():

    response = example_response()

    response["execute_command"] = "some command"

    with pytest.raises(ValueError):

        Diagnosis.model_validate(response)


def test_ollama_client():

    def handler(request):

        assert request.url.path == "/api/chat"

        payload = json.loads(request.content)

        assert payload["stream"] is False

        assert "format" in payload

        return httpx.Response(
            200,

            json={
                "done": True,

                "message": {
                    "content": json.dumps(
                        example_response()
                    )
                }
            }
        )

    transport = httpx.MockTransport(handler)

    with httpx.Client(
        transport=transport
    ) as client:

        llm = OllamaClient(client)

        result = llm.diagnose({
            "event_id": 1,

            "evidence": [
                {"evidence_id": "E-1"}
            ]
        })

    assert result.severity == "CRITICAL"
