"""
[MODUL, INTERFACE & SOLID (OCP, DIP)]
Kontrak metode pembayaran tiket. Dengan adanya interface ini, penambahan
metode bayar baru (misal: Virtual Account, E-Wallet) cukup membuat class baru
yang mengimplementasikan PaymentGatewayInterface tanpa mengubah PaymentService.
"""
from abc import ABC, abstractmethod
from typing import Any


class PaymentGatewayInterface(ABC):
    """
    [INTERFACE & OOP - ABSTRAKSI]
    Kontrak standar untuk setiap gateway pembayaran tiket.
    """
    @abstractmethod
    def get_method_name(self) -> str:
        """Mengembalikan nama metode pembayaran (misal: 'QRIS', 'VIRTUAL_ACCOUNT')."""
        pass

    @abstractmethod
    def generate_reference(self, order: Any) -> str:
        """Menghasilkan kode referensi transaksi unik untuk pesanan."""
        pass