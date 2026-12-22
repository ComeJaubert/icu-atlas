#!/usr/bin/env python3
"""Worker de complétion structurée, sans agent, outils, navigation ni délégation.

Exécuté avec le Python de l'installation Hermes ; authentification existante.
Entrée JSON sur stdin, sortie JSON sur stdout. Aucun secret n'est affiché.
"""
import json
import os
from pathlib import Path
import sys


def main():
    root=Path.home()/'.hermes'/'hermes-agent'
    sys.path.insert(0,str(root))
    import hermes_bootstrap  # Initialise les dépendances existantes, sans lancer un agent.
    import yaml
    from agent.auxiliary_client import call_llm
    profile=os.environ.get('ICU_PANEL','cartographe')
    config=yaml.safe_load((Path.home()/'.hermes/profiles'/profile/'config.yaml').read_text())['model']
    payload=json.load(sys.stdin)
    response=call_llm(provider=config['provider'],model=config['default'],
        messages=[{'role':'system','content':payload['instruction']},{'role':'user','content':json.dumps(payload['donnees'],ensure_ascii=False)}],
        tools=None,timeout=180,max_tokens=6500)
    content=response.choices[0].message.content
    if not content: raise RuntimeError('Réponse vide du lecteur PICO.')
    content=content.strip()
    if content.startswith('```'):
        content=content.split('\n',1)[1].rsplit('```',1)[0].strip()
    result=json.loads(content)
    print(json.dumps({'modele':config['default'],'resultat':result},ensure_ascii=False))


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print('Lecture PICO échouée : '+type(error).__name__,file=sys.stderr)
        sys.exit(1)
