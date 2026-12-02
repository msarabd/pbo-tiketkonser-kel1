"""
[MODUL, KOLEKSI & GENERICS]
Menyediakan struktur data generik menggunakan `TypeVar` dan `Generic[T]` dari modul `typing`.
Dengan Generics, kelas koleksi ini bisa dipakai ulang untuk tipe model apa pun
(misal: MatchPool[UserProfile], MatchPool[Event]) dengan keamanan tipe data (type safety).
"""
from typing import Generic, TypeVar, List, Set, Callable, Optional

T = TypeVar('T')


class MatchPool(Generic[T]):
    """
    [KOLEKSI & GENERICS | OOP - ENKAPSULASI]
    Wadah koleksi generik untuk menampung antrean kandidat bertipe `T`.
    - Menggunakan `List[T]` untuk menjaga urutan kandidat hasil ranking.
    - Menggunakan `Set[str]` untuk menyimpan ID yang dikecualikan (lookup O(1)).
    - Atribut `_items` dan `_excluded_ids` dibuat protected (enkapsulasi) agar
      manipulasi data hanya dilakukan lewat method resmi kelas ini.
    """
    def __init__(self, items: Optional[List[T]] = None, excluded_ids: Optional[Set[str]] = None):
        self._items: List[T] = list(items) if items else []
        self._excluded_ids: Set[str] = excluded_ids if excluded_ids else set()

    def add(self, item: T) -> None:
        self._items.append(item)

    def sort_items(self, key_func: Callable[[T], float], reverse: bool = False) -> None:
        self._items.sort(key=key_func, reverse=reverse)

    def filter_items(self, predicate: Callable[[T], bool]) -> 'MatchPool[T]':
        filtered = [item for item in self._items if predicate(item)]
        return MatchPool[T](items=filtered, excluded_ids=self._excluded_ids)

    def to_list(self) -> List[T]:
        return list(self._items)

    def count(self) -> int:
        return len(self._items)

    @property
    def excluded_count(self) -> int:
        return len(self._excluded_ids)