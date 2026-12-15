# scripts/test_groq_direct.py
import sys
sys.path.insert(0, '.')
from core.graph import appeler_llm

prompt = """Tu es un expert en anatomie chirurgicale PTH.

Question : "pourquoi j'utilise le bistouri"
Outil concerné : bistouri

RÈGLE ABSOLUE : Explique UNIQUEMENT le rôle anatomique du bistouri.

FORMAT OBLIGATOIRE — commence par :
"Le bistouri..." ou "Cet outil..."

INTERDIT :
- Dire "prends le bistouri"
- Dire ce qu'il faut faire

1-2 phrases max. Réponds en français."""

reponse = appeler_llm(prompt)
print(f"Réponse Groq : {reponse}")