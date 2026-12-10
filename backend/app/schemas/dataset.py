from pydantic import BaseModel, ConfigDict, Field


class DatasetMetadataRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    dataset_name: str = Field(
        min_length=2,
        max_length=100
    )

    description: str | None = Field(
        default=None,
        max_length=500
    )


class DatasetMetadataResponse(BaseModel):

    message: str
    dataset_name: str
    description: str | None = None
