import math
import requests
from typing import List, Optional, Set, Dict, Any
from decouple import config

from core.generics import MatchPool
from core.exceptions import SelfSwipeException, NotificationDeliveryException
from .interfaces import MatchingStrategyInterface, NotificationSenderInterface
from .models import UserProfile, FriendRequest


class LocationService:
    """
    [OOP - ABSTRAKSI | SOLID - SRP]
    Utility class untuk komputasi spasial geografi.
    Menyembunyikan kerumitan matematika dari sistem utama dan hanya memiliki
    satu tanggung jawab tunggal: menghitung jarak geografis.
    """

    @staticmethod
    def haversine_distance(
        lat1: Optional[float], lon1: Optional[float],
        lat2: Optional[float], lon2: Optional[float]
    ) -> Optional[float]:
        """
        [OOP - ENKAPSULASI]
        Method dibuat statis (@staticmethod) sehingga bisa langsung dipanggil
        lewat `LocationService.haversine_distance()` tanpa perlu inisialisasi objek.
        """
        if None in (lat1, lon1, lat2, lon2):
            return None

        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c


# ==============================================================================
# IMPLEMENTASI INTERFACE: MATCHING STRATEGY
# ==============================================================================
class DistanceMatchingStrategy(MatchingStrategyInterface):
    """
    [INTERFACE, OOP - INHERITANCE & POLIMORFISME | SOLID - OCP & LSP]
    Mengimplementasikan kontrak MatchingStrategyInterface untuk mengurutkan
    kandidat teman konser murni berdasarkan jarak terdekat.
    """
    def rank_candidates(
        self, user_profile: Optional[UserProfile], candidates: List[UserProfile]
    ) -> List[UserProfile]:
        my_lat = user_profile.latitude if user_profile else None
        my_lon = user_profile.longitude if user_profile else None

        for p in candidates:
            if my_lat is not None and my_lon is not None and p.latitude is not None and p.longitude is not None:
                try:
                    p.calculated_distance = LocationService.haversine_distance(
                        float(my_lat), float(my_lon), float(p.latitude), float(p.longitude)
                    )
                except (TypeError, ValueError):
                    p.calculated_distance = float('inf')
            else:
                p.calculated_distance = float('inf')

        candidates.sort(
            key=lambda x: x.calculated_distance if x.calculated_distance is not None else float('inf')
        )
        return candidates


class VibeAndDistanceMatchingStrategy(MatchingStrategyInterface):
    """
    [INTERFACE, OOP - POLIMORFISME | SOLID - OCP & LSP | KOLEKSI - Dict]
    Strategi baru tanpa mengubah kode DistanceMatchingStrategy (Open/Closed Principle).
    Dapat menggantikan DistanceMatchingStrategy di SwipeMatchingService tanpa
    menimbulkan error (Liskov Substitution Principle).
    """
    def rank_candidates(
        self, user_profile: Optional[UserProfile], candidates: List[UserProfile]
    ) -> List[UserProfile]:
        # Hitung jarak terlebih dahulu agar atribut calculated_distance tetap terisi
        DistanceMatchingStrategy().rank_candidates(user_profile, candidates)

        # [KOLEKSI - Dict] Memetakan ID user ke skor kecocokan profil konser
        score_map: Dict[str, int] = {}
        for p in candidates:
            score = 0
            if user_profile:
                if p.concert_vibe and p.concert_vibe == user_profile.concert_vibe:
                    score += 3
                if p.matching_goal and p.matching_goal == user_profile.matching_goal:
                    score += 2
                if p.social_energy and p.social_energy == user_profile.social_energy:
                    score += 1
            score_map[str(p.user_id)] = score

        # Urutkan dari skor tertinggi, jika seri diurutkan berdasarkan jarak terdekat
        candidates.sort(
            key=lambda x: (
                -score_map.get(str(x.user_id), 0),
                x.calculated_distance if x.calculated_distance is not None else float('inf')
            )
        )
        return candidates


# ==============================================================================
# IMPLEMENTASI INTERFACE: NOTIFICATION SENDER
# ==============================================================================
class FonnteWhatsAppNotifier(NotificationSenderInterface):
    """
    [INTERFACE, EXCEPTION HANDLING | SOLID - SRP & OCP]
    Memisahkan logika pengiriman OTP WhatsApp dari views.py ke kelas khusus.
    Melempar NotificationDeliveryException jika API eksternal gagal merespons.
    """
    def __init__(self, api_token: Optional[str] = None):
        self.api_token = api_token or config('FONNTE_TOKEN')

    def send(self, target: str, message: str) -> bool:
        try:
            response = requests.post(
                'https://api.fonnte.com/send',
                headers={'Authorization': self.api_token},
                data={'target': target, 'message': message},
                timeout=10
            )
            response_data = response.json()
            if not response_data.get('status'):
                reason = response_data.get('reason', 'Alasan tidak diketahui')
                raise NotificationDeliveryException(f"Gagal mengirim pesan WA: {reason}")
            return True
        except requests.RequestException as e:
            raise NotificationDeliveryException(
                f"Terjadi kesalahan sistem saat menghubungi API WhatsApp: {str(e)}"
            )


# ==============================================================================
# SERVICE UTAMA: SWIPE MATCHING & FRIEND REQUEST
# ==============================================================================
class SwipeMatchingService:
    """
    [OOP - ENKAPSULASI & ABSTRAKSI | SOLID - DIP | GENERICS & KOLEKSI]
    Menangani logika pencarian teman ("Tinder Konser") berdasarkan kepemilikan
    tiket dan riwayat swipe.
    """
    def __init__(
        self,
        user: Any,
        event_id: Any,
        strategy: Optional[MatchingStrategyInterface] = None
    ):
        """
        [OOP - ENKAPSULASI | SOLID - DIP]
        Mengunci state user dan event_id di dalam instance, serta menerima
        abstraksi `MatchingStrategyInterface` melalui Dependency Injection.
        Parameter `strategy` bersifat opsional agar pemanggilan lama tetap kompatibel.
        """
        self.user = user
        self.event_id = event_id
        self.user_profile = getattr(user, 'profile', None)
        self.strategy: MatchingStrategyInterface = strategy or DistanceMatchingStrategy()

    def get_potential_matches(self) -> List[UserProfile]:
        """
        [OOP - ABSTRAKSI | KOLEKSI - Set | GENERICS - MatchPool[UserProfile]]
        Menyembunyikan kerumitan query exclude dan ranking dari View.
        """
        sent_to = FriendRequest.objects.filter(
            event_id=self.event_id, sender=self.user
        ).values_list('receiver_id', flat=True)

        responded_to = FriendRequest.objects.filter(
            event_id=self.event_id, receiver=self.user
        ).exclude(status='PENDING').values_list('sender_id', flat=True)

        # [KOLEKSI - Set] Operasi union set untuk mencegah duplikasi ID yang dikecualikan
        excluded_ids: Set[str] = {str(uid) for uid in set(sent_to) | set(responded_to)}

        buyers = list(
            UserProfile.objects.filter(
                user__order__status='PAID',
                user__order__orderitem__category__event_id=self.event_id
            ).exclude(user=self.user).exclude(user__id__in=excluded_ids).distinct()
        )

        # [GENERICS] Membungkus daftar kandidat ke wadah generik bertipe UserProfile
        pool = MatchPool[UserProfile](items=buyers, excluded_ids=excluded_ids)

        # [OOP - POLIMORFISME] Memanggil method interface tanpa peduli kelas konkretnya
        return self.strategy.rank_candidates(self.user_profile, pool.to_list())


class FriendRequestService:
    """
    [SOLID - SRP | EXCEPTION HANDLING]
    Memisahkan logika bisnis pengiriman swipe & pengecekan mutual match dari views.py.
    """
    @staticmethod
    def send_swipe(sender: Any, receiver: Any, event: Any) -> Dict[str, Any]:
        if sender == receiver:
            raise SelfSwipeException()

        existing_req = FriendRequest.objects.filter(
            sender=receiver,
            receiver=sender,
            event=event
        ).first()

        if existing_req:
            existing_req.status = 'MUTUAL'
            existing_req.save(update_fields=['status'])
            return {'status': 'match', 'message': 'Cocok! (Mutual)'}

        _, created = FriendRequest.objects.get_or_create(
            sender=sender,
            receiver=receiver,
            event=event,
            defaults={'status': 'PENDING'}
        )
        return {'status': 'success', 'created': created}