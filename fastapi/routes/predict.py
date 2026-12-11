from fastapi import APIRouter, Depends, HTTPException, Path, Query, status, Request
from sqlmodel import Session, col, select

from db import get_session
from models.auth import User
from models.errors import NOT_FOUND, UNAUTHORIZED
from models.predict import Intent, PredictionRead, PredictRequest, PredictResponse
from models.tables import PredictionRecord

from security.auth import get_current_user
from services.classificador import LoadedClassifier, predict_intent

router = APIRouter(tags=["predict"], responses=UNAUTHORIZED)

# Placeholder ate a entrega do modelo de classificacao de intencao.
STUB_INTENT = Intent.TECHNICAL_ISSUE
STUB_CONFIDENCE = 0.87
STUB_MODEL_VERSION = "stub-0.0.0"


@router.post("/predict", response_model=PredictResponse, summary="Classifica a intenção do ticket")
def predict(
    payload: PredictRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PredictResponse:
    """Recebe o texto de um ticket e devolve a intenção prevista. A previsão é gravada no histórico do
    usuário autenticado.

    - **Autenticação:** Bearer JWT.
    - **Corpo:** `{"text": "..."}` com 3 a 2000 caracteres. Campos extras (ex.: `owner_id`) geram `422`.
    - **Estado atual:** o modelo ainda é um stub (`model_version: stub-0.0.0`) que devolve sempre a mesma
      intenção. O contrato da rota não muda quando o classificador entrar.
    """
    # O dono vem sempre do token validado, nunca do corpo da requisicao.
    record = PredictionRecord(
        owner_id=user.id,
        text=payload.text,
        intent=STUB_INTENT.value,
        confidence=STUB_CONFIDENCE,
        model_version=STUB_MODEL_VERSION,
    )
    session.add(record)
    session.commit()

    return PredictResponse(
        intent=STUB_INTENT,
        confidence=STUB_CONFIDENCE,
        model_version=STUB_MODEL_VERSION,
    )


@router.get(
    "/predictions",
    response_model=list[PredictionRead],
    summary="Lista as predictions do usuário autenticado",
)
def list_predictions(
    skip: int = Query(0, ge=0, description="Quantidade de registros a pular (paginação)"),
    limit: int = Query(50, ge=1, le=100, description="Máximo de registros devolvidos (1 a 100)"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[PredictionRecord]:
    """Devolve somente as predictions cujo dono é o usuário do token, da mais recente para a mais antiga.

    - **Autenticação:** Bearer JWT.
    - Valores fora dos limites de `skip` e `limit` geram `422`.
    """
    statement = (
        select(PredictionRecord)
        .where(PredictionRecord.owner_id == user.id)
        .order_by(col(PredictionRecord.id).desc())
        .offset(skip)
        .limit(limit)
    )
    return list(session.exec(statement).all())


def get_owned_prediction(
    prediction_id: int = Path(ge=1, description="Id da prediction"),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> PredictionRecord:
    """Controle de acesso por ownership (anti-BOLA).

    Toda rota que recebe o id de uma prediction deve depender desta funcao: ela so entrega o recurso
    se o usuario autenticado for o dono. Id inexistente e id de outro usuario produzem a mesma resposta
    (404), para nao revelar quais ids existem. Com 403, um atacante poderia enumerar ids alheios.
    """
    record = session.get(PredictionRecord, prediction_id)
    if record is None or record.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction nao encontrada")
    return record


@router.get(
    "/predictions/{prediction_id}",
    response_model=PredictionRead,
    summary="Detalha uma prediction do usuário autenticado",
    responses=NOT_FOUND,
)
def get_prediction(prediction: PredictionRecord = Depends(get_owned_prediction)) -> PredictionRecord:
    """Devolve uma prediction pelo id, apenas se ela pertencer ao usuário do token.

    - **Autenticação:** Bearer JWT.
    - **Isolamento por dono (anti-BOLA):** id de outro usuário responde `404`, igual a um id inexistente.
    """
    return prediction




# ====== Modelo de classificação TP4 ==========
def get_classifier(request: Request) -> LoadedClassifier:
    classifier = getattr(request.app.state, "classifier", None)
    if classifier is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelo de classificação não carregado",
        )
    return classifier


@router.post("/classify", response_model=PredictResponse, summary="Classifica a intenção do ticket description e retorna a probabilidade",)
def classify_text(
    payload: PredictRequest, 
    user: User = Depends(get_current_user), 
    session: Session = Depends(get_session),
    classifier = Depends(get_classifier), 
    ) -> PredictResponse:
    """
    Recebe `{"text": "..."}`, autentica via Bearer JWT, executa o pipeline treinado e devolve
    a intenção prevista, a probabilidade associada e o modelo utilizado.
    """
    
    intent, probability, model = predict_intent(classifier, payload.text)

    record = PredictionRecord(
        owner_id=user.id,
        text=payload.text,
        intent=intent.value,
        confidence=probability,
        model_version=model,
    )
    session.add(record)
    session.commit()

    return PredictResponse(
        intent=intent,
        confidence=probability,
        model_version=model,
    )
