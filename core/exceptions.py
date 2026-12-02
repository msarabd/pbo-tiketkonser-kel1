"""
[MODUL & EXCEPTION HANDLING]
Modul khusus untuk menampung seluruh Custom Exception bisnis aplikasi KonserKU.
Pemisahan ini menerapkan prinsip modularity agar error bisnis (tiket habis,
konser expired, swipe diri sendiri) terpisah dari error teknis bawaan Python/Django.
"""


class KonserKUException(Exception):
    """
    [OOP - INHERITANCE & ENKAPSULASI]
    Kelas induk (Base Exception) yang mewarisi kelas bawaan `Exception`.
    Membungkus atribut `message` dan `code` agar format error seragam di seluruh app.
    """
    def __init__(self, message: str, code: str = "APP_ERROR"):
        self.message = message
        self.code = code
        super().__init__(self.message)


# ==============================================================================
# EXCEPTION DOMAIN TICKETING (INHERITANCE)
# ==============================================================================
class InvalidTicketQuantityException(KonserKUException):
    """Dilempar jika jumlah tiket <= 0, bukan angka, atau kategori tidak valid."""
    def __init__(self, message: str = "Jumlah tiket tidak valid."):
        super().__init__(message, code="INVALID_QUANTITY")


class TicketSoldOutException(KonserKUException):
    """Dilempar jika jumlah pesanan melebihi sisa kuota tiket."""
    def __init__(self, sisa_kuota: int):
        super().__init__(
            f"Gagal. Sisa kuota tiket ini hanya {sisa_kuota}.",
            code="TICKET_SOLD_OUT"
        )


class EventExpiredException(KonserKUException):
    """Dilempar jika pengguna mencoba memesan tiket konser yang sudah berakhir."""
    def __init__(self, message: str = "Pemesanan ditolak. Konser ini telah berakhir."):
        super().__init__(message, code="EVENT_EXPIRED")


class OrderNotFoundException(KonserKUException):
    """Dilempar jika pesanan tidak ditemukan atau statusnya bukan PENDING."""
    def __init__(self, message: str = "Pesanan tidak ditemukan atau sudah dibayar."):
        super().__init__(message, code="ORDER_NOT_FOUND")


# ==============================================================================
# EXCEPTION DOMAIN ACCOUNTS & MATCHING (INHERITANCE)
# ==============================================================================
class SelfSwipeException(KonserKUException):
    """Dilempar jika pengguna mencoba mengirim FriendRequest ke dirinya sendiri."""
    def __init__(self, message: str = "Tidak valid: tidak bisa swipe akun sendiri."):
        super().__init__(message, code="SELF_SWIPE")


class NotificationDeliveryException(KonserKUException):
    """Dilempar jika pengiriman pesan OTP ke layanan eksternal (Fonnte) gagal."""
    def __init__(self, message: str = "Gagal mengirim notifikasi ke layanan eksternal."):
        super().__init__(message, code="NOTIFICATION_FAILED")