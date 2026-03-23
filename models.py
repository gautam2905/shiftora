from pydantic import BaseModel, Field
from typing import Optional


class UserContext(BaseModel):
    nationality: Optional[str] = None
    residencyCountry: Optional[str] = None
    travelMonth: Optional[str] = None
    interests: Optional[list[str]] = None
    hasVisaOrPermitIn: Optional[list[str]] = None
    travelGroup: Optional[str] = None
    stayingWithFamily: Optional[bool] = None
    purpose: Optional[str] = None
    travelInDays: Optional[int] = None        


class ChatRequest(BaseModel):
    message: str
    context: Optional[UserContext] = None


class DocumentItem(BaseModel):
    docCode: str
    mandatory: bool
    notes: Optional[str] = None


class FinalResult(BaseModel):
    destinations: list[str] = Field(default_factory=list)
    skuCodes: list[str] = Field(default_factory=list)
    documents: list[DocumentItem] = Field(default_factory=list)
    processingTimeDays: int = 0
    minLeadTimeDays: Optional[int] = None     


class TraceRetrieved(BaseModel):
    skuCodes: list[str] = Field(default_factory=list)
    configIds: list[str] = Field(default_factory=list)
    knowledgeSourceIds: list[str] = Field(default_factory=list)


class TraceResult(BaseModel):
    retrieved: TraceRetrieved = Field(default_factory=TraceRetrieved)
    matchedRules: list[dict] = Field(default_factory=list)
    appliedAdjustments: list[dict] = Field(default_factory=list)


class MetaResult(BaseModel):
    latencyMs: int = 0


class ChatResponse(BaseModel):
    answerText: str
    final: FinalResult = Field(default_factory=FinalResult)
    trace: TraceResult = Field(default_factory=TraceResult)
    meta: MetaResult = Field(default_factory=MetaResult)
