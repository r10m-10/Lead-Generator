from pydantic import BaseModel, model_validator, Field, ConfigDict
from typing import Optional, List

class QueryBatch(BaseModel):
    query: str
    n_leads: int

class LeadsRequest(BaseModel):
    batches: List[QueryBatch]

class LeadLog(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    log: str = Field(min_length=3, max_length=1000)