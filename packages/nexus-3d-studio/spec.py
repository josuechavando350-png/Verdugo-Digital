"""Strict JSON subset of YAML 1.2. The scene never carries shell commands or paths."""
from datetime import datetime
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
import json


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Site(Strict):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    sun: str

    @model_validator(mode="after")
    def offset(self):
        if datetime.fromisoformat(self.sun).utcoffset() is None:
            raise ValueError("El sol requiere un horario con zona UTC explícita")
        return self


class Building(Strict):
    width: float = Field(ge=16, le=30)
    depth: float = Field(ge=8, le=16)
    levels: int = Field(ge=1, le=6)
    storey: float = Field(ge=2.8, le=4.2)
    terrace: float = Field(ge=1.8, le=3.6)

    outline: list[tuple[float,float]] | None = Field(default=None, min_length=4, max_length=24)

    @model_validator(mode="after")
    def footprint(self):
        if self.outline is not None:
            from shapely.geometry import Polygon
            poly=Polygon(self.outline)
            if not poly.is_valid or not poly.exterior.is_ccw or poly.bounds!=(0,0,1,1):
                raise ValueError("Contorno inválido o incompleto")
            for a,b in zip(self.outline,self.outline[1:]+self.outline[:1]):
                if (a[0]==b[0]) == (a[1]==b[1]):
                    raise ValueError("Los lados deben ser ortogonales y no nulos")
        return self

    @property
    def height(self):
        return round(self.levels * self.storey + .42, 6)

    def dimensions(self):
        return [self.width, self.depth, self.height]


class Camera(Strict):
    position: tuple[float, float, float]
    aim: tuple[float, float, float]
    lens_mm: float = Field(ge=24, le=35)

    @model_validator(mode="after")
    def valid(self):
        from math import dist
        if dist(self.position[:2], self.aim[:2]) < 2 or max(map(abs, self.position + self.aim)) > 250:
            raise ValueError("Cámara fuera de rango")
        return self


class Materials(Strict):
    stucco: Literal["white_plaster_02"]
    timber: Literal["wood_floor_deck"]
    sand: Literal["coast_sand_01"]
    rock: Literal["rocky_terrain_02"]


class Review(Strict):
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    proposal_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    polygon: int = Field(gt=0)
    width: float
    depth: float
    confirmed: bool

    @model_validator(mode="after")
    def approval(self):
        if not self.confirmed:
            raise ValueError("Falta confirmación explícita")
        return self


class Scene(Strict):
    review: Review | None = None

    @model_validator(mode="after")
    def approval(self):
        if self.review and (self.review.width, self.review.depth) != (self.building.width, self.building.depth):
            raise ValueError("Las cotas cambiaron. Se requiere otra revisión")
        return self

    project: str = Field(pattern=r"^[a-z][a-z0-9-]{0,47}$")
    units: Literal["m"]
    site: Site
    building: Building
    camera: Camera
    materials: Materials
    sky: Literal["kloofendal_48d_partly_cloudy_puresky"]
    palms: int = Field(ge=0, le=5)
    outputs: list[Literal["model", "scene", "render", "video", "web", "plan-out", "sheet"]] = Field(min_length=1)


def read(path=Path("scene.yaml")):
    def unique(pairs):
        d = dict(pairs)
        if len(d) != len(pairs):
            raise ValueError("Campo repetido en la escena")
        return d
    if path.stat().st_size > 65536:
        raise ValueError("Escena demasiado grande")
    raw = path.read_bytes()
    json.loads(raw, object_pairs_hook=unique)
    return Scene.model_validate_json(raw)
