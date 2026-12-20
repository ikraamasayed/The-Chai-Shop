from django.db.models import Count
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.permissions import BasePermission, IsAuthenticatedOrReadOnly, SAFE_METHODS
from .models import ChaiVariety, ChaiReview, Store, ChaiCertificate
from .serializers import ChaiVarietySerializer, ChaiReviewSerializer, StoreSerializer, ChaiCertificateSerializer


# anyone can read, only the person who wrote a review can change or delete it
class IsOwnerOrReadOnly(BasePermission):
  def has_object_permission(self, request, view, obj):
    if request.method in SAFE_METHODS:
      return True
    return obj.user == request.user


# /api/chais/?type=ML&search=masala&ordering=name
class ChaiVarietyViewSet(viewsets.ModelViewSet):
  serializer_class = ChaiVarietySerializer
  permission_classes = [IsAuthenticatedOrReadOnly]
  filter_backends = [SearchFilter, OrderingFilter]
  search_fields = ['name', 'description']
  ordering_fields = ['name', 'date_added', 'type']

  def get_queryset(self):
    # count the stores in the same query instead of asking once per chai
    queryset = ChaiVariety.objects.select_related('certificate').annotate(store_count=Count('stores')).order_by('id')
    chai_type = self.request.query_params.get('type')
    if chai_type:
      chai_type = chai_type.upper()
      if chai_type not in dict(ChaiVariety.CHAI_TYPE_CHOICES):
        raise ValidationError({'type': f'{chai_type} is not a chai type'})
      queryset = queryset.filter(type=chai_type)
    return queryset


# /api/stores/?chai=1  same lookup the chai_stores page does
class StoreViewSet(viewsets.ModelViewSet):
  serializer_class = StoreSerializer
  permission_classes = [IsAuthenticatedOrReadOnly]
  filter_backends = [SearchFilter, OrderingFilter]
  search_fields = ['name', 'location']
  ordering_fields = ['name', 'location']

  def get_queryset(self):
    queryset = Store.objects.prefetch_related('chai_varieties').order_by('id')
    chai_id = self.request.query_params.get('chai')
    if chai_id:
      if not chai_id.isdigit():
        raise ValidationError({'chai': 'chai has to be a chai id'})
      queryset = queryset.filter(chai_varieties__id=chai_id)
    return queryset


# /api/reviews/?chai=1&ordering=-rating
class ChaiReviewViewSet(viewsets.ModelViewSet):
  serializer_class = ChaiReviewSerializer
  permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
  filter_backends = [OrderingFilter]
  ordering_fields = ['date_added', 'rating']

  def get_queryset(self):
    queryset = ChaiReview.objects.select_related('user', 'chai').order_by('-date_added')
    chai_id = self.request.query_params.get('chai')
    if chai_id:
      if not chai_id.isdigit():
        raise ValidationError({'chai': 'chai has to be a chai id'})
      queryset = queryset.filter(chai_id=chai_id)
    return queryset

  # the review belongs to whoever the token says is asking
  def perform_create(self, serializer):
    serializer.save(user=self.request.user)


class ChaiCertificateViewSet(viewsets.ModelViewSet):
  serializer_class = ChaiCertificateSerializer
  permission_classes = [IsAuthenticatedOrReadOnly]
  filter_backends = [OrderingFilter]
  ordering_fields = ['issued_date', 'valid_until']

  def get_queryset(self):
    queryset = ChaiCertificate.objects.select_related('chai').order_by('id')
    chai_id = self.request.query_params.get('chai')
    if chai_id:
      if not chai_id.isdigit():
        raise ValidationError({'chai': 'chai has to be a chai id'})
      queryset = queryset.filter(chai_id=chai_id)
    return queryset
