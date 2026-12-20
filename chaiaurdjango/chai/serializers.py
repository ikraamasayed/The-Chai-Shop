from rest_framework import serializers
from .models import ChaiVariety, ChaiReview, Store, ChaiCertificate


# one-to-one, so it rides along inside the chai
class ChaiCertificateSerializer(serializers.ModelSerializer):
  class Meta:
    model = ChaiCertificate
    fields = ['id', 'chai', 'certificate_number', 'issued_date', 'valid_until']

  # a certificate that expires before it was issued is a typo, not data
  def validate(self, data):
    issued = data.get('issued_date') or getattr(self.instance, 'issued_date', None)
    valid = data.get('valid_until') or getattr(self.instance, 'valid_until', None)
    if issued and valid and valid <= issued:
      raise serializers.ValidationError({'valid_until': 'valid_until has to be after issued_date'})
    return data


class ChaiVarietySerializer(serializers.ModelSerializer):
  type_label = serializers.CharField(source='get_type_display', read_only=True)
  certificate = ChaiCertificateSerializer(read_only=True)
  store_count = serializers.IntegerField(read_only=True)

  class Meta:
    model = ChaiVariety
    fields = ['id', 'name', 'type', 'type_label', 'description', 'image', 'date_added', 'certificate', 'store_count']
    read_only_fields = ['id', 'date_added']

  def validate_name(self, value):
    value = value.strip()
    if not value:
      raise serializers.ValidationError('name cannot be blank')
    return value

  def validate_description(self, value):
    return value.strip()


class ChaiReviewSerializer(serializers.ModelSerializer):
  # the user comes from the token, never from the request body
  user = serializers.PrimaryKeyRelatedField(read_only=True)
  username = serializers.CharField(source='user.username', read_only=True)

  class Meta:
    model = ChaiReview
    fields = ['id', 'chai', 'user', 'username', 'rating', 'comment', 'date_added']
    read_only_fields = ['id', 'date_added']

  # five stars is the whole scale
  def validate_rating(self, value):
    if value < 1 or value > 5:
      raise serializers.ValidationError('rating has to be between 1 and 5')
    return value

  def validate_comment(self, value):
    value = value.strip()
    if not value:
      raise serializers.ValidationError('comment cannot be blank')
    return value


class StoreSerializer(serializers.ModelSerializer):
  chai_varieties = serializers.PrimaryKeyRelatedField(queryset=ChaiVariety.objects.all(), many=True)

  class Meta:
    model = Store
    fields = ['id', 'name', 'location', 'chai_varieties']

  def validate_name(self, value):
    value = value.strip()
    if not value:
      raise serializers.ValidationError('name cannot be blank')
    return value
