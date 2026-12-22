#!/usr/bin/env python3
"""Migration conservatrice du suivi des questions ; restauration si le contrôle échoue."""
from pathlib import Path
from lib_notes import DATA_DIR, read_table, write_table
from schema_base import SCHEMA, entetes, check, ecrire_colonnes_md


def main():
    paths = {name: Path(DATA_DIR)/(name+'.csv') for name in SCHEMA}
    before = {name: p.read_bytes() if p.exists() else None for name,p in paths.items()}
    try:
        for name,path in paths.items():
            if path.exists():
                cols,rows=read_table(name)
                if set(cols)-set(entetes(name)):
                    raise ValueError('Colonnes non prévues : '+name)
            else:
                rows=[]
            for row in rows:
                if name=='questions':
                    row.setdefault('etat_question','active')
                    row.setdefault('question_canonique','')
                if name=='publication_question':
                    row.setdefault('etat_lien','interprete')
                    row.setdefault('justification',row.get('commentaire',''))
            write_table(name,entetes(name),rows)
        if check():
            raise ValueError('Migration refusée par le schéma.')
    except BaseException:
        for name,content in before.items():
            if content is not None:
                paths[name].write_bytes(content)
            elif paths[name].exists():
                paths[name].unlink()
        raise
    ecrire_colonnes_md()
    print('Migration terminée : identifiants et liens existants conservés.')


if __name__=='__main__':
    from lib_execution import database_lock
    with database_lock():
        main()
