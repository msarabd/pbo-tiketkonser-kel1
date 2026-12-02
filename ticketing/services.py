import re
import uuid
from typing import Tuple, Optional, List
from django.db import transaction

from core.exceptions import (
    InvalidTicketQuantityException,
    TicketSoldOutException,
    EventExpiredException,
    OrderNotFoundException,
)
from .interfaces import PaymentGatewayInterface
from .models import TicketCategory, Order, OrderItem, Payment, Ticket


class MessageCensorService:
    """
    [SOLID - SRP | OOP - ENKAPSULASI | KOLEKSI - Tuple]
    Dipindahkan dari ticketing/views.py agar layer view hanya fokus pada HTTP.
    Menggunakan `Tuple[str, ...]` (koleksi immutable) agar daftar kata terlarang
    tidak berubah secara tidak sengaja saat runtime.
    """
    KATA_KASAR: Tuple[str, ...] = (
        'anjing', 'babi', 'bangsat', 'tolol', 'goblok', 'kontol', 'memek'
    )

    @classmethod
    def sensor(cls, teks: Optional[str]) -> Optional[str]:
        if not teks:
            return teks
        for kata in cls.KATA_KASAR:
            pola_kasar = re.compile(r'\b' + re.escape(kata) + r'\b', re.IGNORECASE)
            teks = pola_kasar.sub('*' * len(kata), teks)
        pola_telepon = re.compile(r'\b(\d{5,7})(\d{5})\b')
        teks = pola_telepon.sub(r'\g<1>*****', teks)
        return teks


# ==============================================================================
# IMPLEMENTASI INTERFACE: PAYMENT GATEWAY (OCP & LSP)
# ==============================================================================
class QRISPaymentGateway(PaymentGatewayInterface):
    """[INTERFACE, OOP - INHERITANCE & POLIMORFISME | SOLID - OCP]"""
    def get_method_name(self) -> str:
        return "QRIS"

    def generate_reference(self, order: Order) -> str:
        return f"QRIS-{uuid.uuid4().hex[:8].upper()}"


class VirtualAccountPaymentGateway(PaymentGatewayInterface):
    """
    [INTERFACE, OOP - POLIMORFISME | SOLID - OCP & LSP]
    Contoh penambahan metode pembayaran baru tanpa memodifikasi PaymentService.
    Dapat menggantikan QRISPaymentGateway kapan saja (Liskov Substitution Principle).
    """
    def get_method_name(self) -> str:
        return "VIRTUAL_ACCOUNT"

    def generate_reference(self, order: Order) -> str:
        return f"VA-{uuid.uuid4().hex[:10].upper()}"


# ==============================================================================
# SERVICE TRANSAKSI (SRP, DIP, EXCEPTION HANDLING, KOLEKSI)
# ==============================================================================
class TicketBookingService:
    """
    [SOLID - SRP | EXCEPTION HANDLING | KOLEKSI - List]
    Bertanggung jawab khusus untuk validasi aturan bisnis dan penguncian kuota
    tiket secara atomik (mencegah race condition).
    """
    def book_ticket(self, user, category_id, quantity) -> Order:
        try:
            qty = int(quantity)
            if qty <= 0:
                raise InvalidTicketQuantityException("Jumlah tiket tidak valid.")
        except (ValueError, TypeError):
            raise InvalidTicketQuantityException("Format jumlah tiket salah.")

        with transaction.atomic():
            try:
                category = TicketCategory.objects.select_for_update().get(id=category_id)
            except TicketCategory.DoesNotExist:
                raise InvalidTicketQuantityException("Kategori tiket tidak ditemukan.")

            if category.event.time_status == 'EXPIRED':
                raise EventExpiredException()

            if category.kuota < qty:
                raise TicketSoldOutException(sisa_kuota=category.kuota)

            category.kuota -= qty
            category.save(update_fields=['kuota'])

            pesanan = Order.objects.create(
                user=user,
                total_harga=category.harga * qty,
                status='PENDING'
            )

            order_items: List[OrderItem] = [
                OrderItem(order=pesanan, category=category, harga_satuan=category.harga)
                for _ in range(qty)
            ]
            OrderItem.objects.bulk_create(order_items)

        return pesanan


class PaymentService:
    """
    [SOLID - SRP & DIP | OOP - ENKAPSULASI & POLIMORFISME | EXCEPTION HANDLING]
    Bergantung pada abstraksi `PaymentGatewayInterface` melalui constructor injection,
    bukan bergantung langsung pada implementasi QRIS saja.
    """
    def __init__(self, gateway: Optional[PaymentGatewayInterface] = None):
        self.gateway: PaymentGatewayInterface = gateway or QRISPaymentGateway()

    def process_payment_and_issue_tickets(self, user, order_id) -> Order:
        with transaction.atomic():
            try:
                pesanan = Order.objects.select_for_update().get(
                    id=order_id, user=user, status='PENDING'
                )
            except Order.DoesNotExist:
                raise OrderNotFoundException()

            pesanan.status = 'PAID'
            pesanan.save(update_fields=['status'])

            Payment.objects.create(
                order=pesanan,
                metode=self.gateway.get_method_name(),
                status_bayar='PAID',
                kode_referensi=self.gateway.generate_reference(pesanan)
            )

            items = pesanan.orderitem_set.all()
            tickets: List[Ticket] = [
                Ticket(
                    order_item=item,
                    kode_qr=f"TIX-{uuid.uuid4().hex.upper()}",
                    sudah_dipakai=False
                )
                for item in items
            ]
            Ticket.objects.bulk_create(tickets)

            return pesanan


# ==============================================================================
# WRAPPER FUNGSI (BACKWARD COMPATIBILITY)
# ==============================================================================
def book_ticket_securely(user, category_id, quantity) -> Order:
    """Mempertahankan kompatibilitas jika ada modul lain yang memanggil fungsi lama."""
    return TicketBookingService().book_ticket(user, category_id, quantity)


def process_payment_and_issue_tickets(user, order_id) -> Order:
    """Mempertahankan kompatibilitas jika ada modul lain yang memanggil fungsi lama."""
    return PaymentService(gateway=QRISPaymentGateway()).process_payment_and_issue_tickets(user, order_id)