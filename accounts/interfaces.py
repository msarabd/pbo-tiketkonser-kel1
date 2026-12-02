"""
[MODUL, INTERFACE & SOLID (ISP, OCP, DIP)]
Mendefinisikan kontrak (Interface) menggunakan `ABC` dan `@abstractmethod`.
Menerapkan Interface Segregation Principle (ISP): kontrak dipecah menjadi
interface kecil yang spesifik (Matching vs Notifikasi) agar kelas implementasi
tidak dipaksa mengimplementasikan method yang tidak dibutuhkannya.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Any


class MatchingStrategyInterface(ABC):
    """
    [INTERFACE & OOP - ABSTRAKSI]
    Kontrak wajib untuk semua algoritma pengurutan kandidat teman konser.
    """
    @abstractmethod
    def rank_candidates(self, user_profile: Optional[Any], candidates: List[Any]) -> List[Any]:
        """Mengurutkan daftar kandidat UserProfile berdasarkan strategi tertentu."""
        pass


class NotificationSenderInterface(ABC):
    """
    [INTERFACE & OOP - ABSTRAKSI]
    Kontrak wajib untuk layanan pengirim notifikasi (WhatsApp, Email, SMS, dll).
    """
    @abstractmethod
    def send(self, target: str, message: str) -> bool:
        """Mengirim pesan notifikasi ke tujuan tertentu."""
        pass