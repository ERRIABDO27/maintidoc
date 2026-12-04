"""Encodeurs : BGE-M3 pour le texte, encodeur texte-image (compatible CLIP) pour figures et photos.

Deux encodeurs texte-image sont disponibles et comparés par scripts/benchmark_encodeurs.py :
- clip-multilingue : sentence-transformers/clip-ViT-B-32-multilingual-v1 (texte, 50+ langues)
  aligné sur l'encodeur d'images clip-ViT-B-32 ;
- siglip2 : google/siglip2-base-patch16-224 (texte multilingue et images dans le même modèle).
"""
from __future__ import annotations

import numpy as np
import torch
from PIL import Image


def _norm(x: np.ndarray) -> np.ndarray:
    return x / np.clip(np.linalg.norm(x, axis=1, keepdims=True), 1e-9, None)


class EncodeurTexte:
    """BGE-M3 (vecteurs denses 1024 dimensions, multilingue, contexte jusqu'à 8192 tokens)."""
    nom = "BAAI/bge-m3"
    dim = 1024

    def __init__(self, modele: str = "BAAI/bge-m3", device: str = "cuda"):
        from sentence_transformers import SentenceTransformer
        self.modele = SentenceTransformer(modele, device=device,
                                          model_kwargs={"torch_dtype": torch.float16} if device == "cuda" else {})
        self.modele.max_seq_length = 1024

    def encoder(self, textes: list[str]) -> np.ndarray:
        return self.modele.encode(textes, batch_size=16, normalize_embeddings=True, convert_to_numpy=True)


class EncodeurImage:
    """Interface : encoder_textes(list[str]) et encoder_images(list[PIL]) dans le même espace."""
    nom: str
    dim: int

    def encoder_textes(self, textes: list[str]) -> np.ndarray: ...
    def encoder_images(self, images: list[Image.Image]) -> np.ndarray: ...


class ClipMultilingue(EncodeurImage):
    nom = "sentence-transformers/clip-ViT-B-32-multilingual-v1"
    dim = 512

    def __init__(self, device: str = "cuda"):
        from sentence_transformers import SentenceTransformer
        self.txt = SentenceTransformer("sentence-transformers/clip-ViT-B-32-multilingual-v1", device=device)
        self.img = SentenceTransformer("sentence-transformers/clip-ViT-B-32", device=device)

    def encoder_textes(self, textes):
        return self.txt.encode(textes, batch_size=32, normalize_embeddings=True, convert_to_numpy=True)

    def encoder_images(self, images):
        return self.img.encode([i.convert("RGB") for i in images], batch_size=16, normalize_embeddings=True,
                               convert_to_numpy=True)


class SigLIP2(EncodeurImage):
    nom = "google/siglip2-base-patch16-224"
    dim = 768

    def __init__(self, device: str = "cuda"):
        from transformers import AutoModel, AutoProcessor
        self.device = device
        self.model = AutoModel.from_pretrained(self.nom).to(device).eval()
        self.proc = AutoProcessor.from_pretrained(self.nom)

    @staticmethod
    def _vecteurs(sortie) -> torch.Tensor:
        # selon la version de transformers, get_*_features renvoie un tenseur ou un objet de sortie
        return sortie if isinstance(sortie, torch.Tensor) else sortie.pooler_output

    @torch.inference_mode()
    def encoder_textes(self, textes):
        out = []
        for i in range(0, len(textes), 32):
            inp = self.proc(text=[t.lower() for t in textes[i:i + 32]], padding="max_length", max_length=64,
                            truncation=True, return_tensors="pt").to(self.device)
            out.append(self._vecteurs(self.model.get_text_features(**inp)).float().cpu().numpy())
        return _norm(np.concatenate(out))

    @torch.inference_mode()
    def encoder_images(self, images):
        out = []
        for i in range(0, len(images), 16):
            inp = self.proc(images=[im.convert("RGB") for im in images[i:i + 16]], return_tensors="pt").to(self.device)
            out.append(self._vecteurs(self.model.get_image_features(**inp)).float().cpu().numpy())
        return _norm(np.concatenate(out))


ENCODEURS_IMAGE = {"clip-multilingue": ClipMultilingue, "siglip2": SigLIP2,
                   ClipMultilingue.nom: ClipMultilingue, SigLIP2.nom: SigLIP2}


def creer_encodeur_image(nom: str, device: str = "cuda") -> EncodeurImage:
    return ENCODEURS_IMAGE[nom](device=device)
