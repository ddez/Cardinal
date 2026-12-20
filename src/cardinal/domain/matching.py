"""Détection de doublons : fonctions pures, sans I/O."""

from collections import defaultdict
from collections.abc import Callable, Iterator, Sequence
from itertools import combinations

from rapidfuzz import fuzz

from cardinal.domain.models import Contact, DuplicateGroup
from cardinal.domain.normalize import name_key

# Échelle ordinale : seul l'ordre compte (tri de la revue, seuil d'auto-fusion).
SCORE_EMAIL = 100
SCORE_TEL = 90
SCORE_NOM = 70
SCORE_NOM_PROCHE = 60

_Link = tuple[int, int, int, str]  # (id_a, id_b, score, raison)


def find_duplicate_groups(
    contacts: Sequence[Contact],
    *,
    max_shared: int = 3,
    fuzzy_threshold: float = 90.0,
    max_block: int = 100,
) -> list[DuplicateGroup]:
    """Groupes de contacts probablement identiques, du plus sûr au moins sûr.

    - email/téléphone partagé par plus de `max_shared` contacts : ignoré
      (ligne familiale, contact@entreprise.fr...) ;
    - noms d'un seul mot : jamais rapprochés ;
    - mot de nom présent chez plus de `max_block` contacts : ne sert pas à comparer.
    """
    candidates = [c for c in contacts if c.id is not None]
    links: list[_Link] = [
        *_shared_key_links(candidates, lambda c: c.emails, SCORE_EMAIL,
                           "email identique", max_shared),
        *_shared_key_links(candidates, lambda c: c.tels, SCORE_TEL,
                           "téléphone identique", max_shared),
        *_name_links(candidates, fuzzy_threshold, max_block),
    ]
    return _group(links)


def _shared_key_links(
    contacts: Sequence[Contact],
    keys_of: Callable[[Contact], Sequence[str]],
    score: int,
    raison: str,
    max_shared: int,
) -> Iterator[_Link]:
    index: dict[str, list[int]] = defaultdict(list)
    for c in contacts:
        for key in set(keys_of(c)):
            index[key].append(c.id)
    for ids in index.values():
        if 2 <= len(ids) <= max_shared:
            for other in ids[1:]:
                yield ids[0], other, score, raison


def _name_links(
    contacts: Sequence[Contact], threshold: float, max_block: int
) -> Iterator[_Link]:
    keys: dict[int, str] = {}
    for c in contacts:
        key = name_key(c.prenom, c.nom) or name_key(c.fn)
        if len(key.split()) >= 2:  # « Maman », « Garage » : trop ambigu
            keys[c.id] = key

    # Noms identiques (après accents, casse, ordre des mots)
    by_key: dict[str, list[int]] = defaultdict(list)
    for cid, key in keys.items():
        by_key[key].append(cid)
    for ids in by_key.values():
        for other in ids[1:]:
            yield ids[0], other, SCORE_NOM, "nom identique"

    # Noms proches : on ne compare que des contacts partageant au moins un mot
    blocks: dict[str, list[int]] = defaultdict(list)
    for cid, key in keys.items():
        for token in set(key.split()):
            if len(token) >= 3:
                blocks[token].append(cid)

    seen: set[tuple[int, int]] = set()
    for ids in blocks.values():
        if len(ids) > max_block:
            continue
        for a, b in combinations(sorted(ids), 2):
            if (a, b) in seen:
                continue
            seen.add((a, b))
            if keys[a] != keys[b] and fuzz.ratio(keys[a], keys[b]) >= threshold:
                yield a, b, SCORE_NOM_PROCHE, "nom proche"


class _UnionFind:
    def __init__(self) -> None:
        self._parent: dict[int, int] = {}

    def find(self, x: int) -> int:
        self._parent.setdefault(x, x)
        while self._parent[x] != x:
            self._parent[x] = self._parent[self._parent[x]]
            x = self._parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """Relie a et b. Retourne True si ce lien a réellement fusionné deux ensembles."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self._parent[rb] = ra
        return True


def _group(links: list[_Link]) -> list[DuplicateGroup]:
    uf = _UnionFind()
    used: list[tuple[int, int]] = []  # (id, score) des liens indispensables à la connexité
    for a, b, score, _ in sorted(links, key=lambda link: -link[2]):
        if uf.union(a, b):
            used.append((a, score))

    members: dict[int, set[int]] = defaultdict(set)
    raisons: dict[int, set[str]] = defaultdict(set)
    for a, b, _, raison in links:
        root = uf.find(a)
        members[root].update((a, b))
        raisons[root].add(raison)

    weakest: dict[int, int] = {}
    for a, score in used:
        root = uf.find(a)
        weakest[root] = min(weakest.get(root, score), score)

    groups = [
        DuplicateGroup(tuple(sorted(ids)), weakest[root], tuple(sorted(raisons[root])))
        for root, ids in members.items()
    ]
    return sorted(groups, key=lambda g: (-g.score, g.contact_ids))