import base64
import tempfile
from datetime import timedelta
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from django.utils import timezone
from .models import ChaiVariety, ChaiReview, Store, ChaiCertificate

# 1x1 png, only here so the ImageField has a real image to check
TINY_PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGM8UaHBwMDAxMDAwMDAAAARqgFsecZ2JgAAAABJRU5ErkJggg==')

# uploads go to a throwaway folder so the repo stays clean
TEST_MEDIA_ROOT = tempfile.mkdtemp()


def chai_image():
  return SimpleUploadedFile('tea.png', TINY_PNG, content_type='image/png')


def make_chai(name='Small Ginger Tea', chai_type='GR'):
  return ChaiVariety.objects.create(name=name, image='chais/ginnger_tea.jpg', type=chai_type, description=f'{name} description')


# the site he already had still has to work after the API is added
@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class SiteTests(TestCase):
  def setUp(self):
    self.chai = make_chai()
    self.store = Store.objects.create(name='Jaipur tea store', location='Jaipur')
    self.store.chai_varieties.add(self.chai)

  def test_all_chai_page(self):
    response = self.client.get('/chai/')
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, 'Small Ginger Tea')

  def test_chai_detail_page(self):
    response = self.client.get(f'/chai/{self.chai.id}/')
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, 'Small Ginger Tea')

  def test_chai_stores_page_lists_the_stores(self):
    response = self.client.post('/chai/chai_stores/', {'chai_variety': self.chai.id})
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, 'Jaipur tea store')

  def test_missing_chai_is_404(self):
    self.assertEqual(self.client.get('/chai/9999/').status_code, 404)

  def test_home_page(self):
    self.assertEqual(self.client.get('/').status_code, 200)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class AuthTests(TestCase):
  def setUp(self):
    # DRF client, so format='json' really sends json
    self.client = APIClient()
    self.user = User.objects.create_user(username='ikrama', password='chai12345')
    self.chai = make_chai()

  def access_token(self, password='chai12345'):
    response = self.client.post('/api/token/', {'username': 'ikrama', 'password': password})
    return response.json()['access']

  def test_token_for_right_password(self):
    response = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'chai12345'})
    self.assertEqual(response.status_code, 200)
    self.assertIn('access', response.json())
    self.assertIn('refresh', response.json())

  def test_token_for_wrong_password(self):
    response = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'wrong'})
    self.assertEqual(response.status_code, 401)

  def test_refresh_gives_a_new_access_token(self):
    pair = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'chai12345'}).json()
    response = self.client.post('/api/token/refresh/', {'refresh': pair['refresh']})
    self.assertEqual(response.status_code, 200)
    self.assertIn('access', response.json())

  def test_refresh_with_garbage_token(self):
    response = self.client.post('/api/token/refresh/', {'refresh': 'not.a.token'})
    self.assertEqual(response.status_code, 401)

  def test_read_works_without_a_token(self):
    self.assertEqual(self.client.get('/api/chais/').status_code, 200)

  def test_write_without_a_token_is_refused(self):
    response = self.client.post('/api/chais/', {'name': 'Kiwi Chai', 'type': 'KL', 'image': chai_image()})
    self.assertEqual(response.status_code, 401)
    self.assertEqual(ChaiVariety.objects.count(), 1)

  def test_write_with_a_token_is_allowed(self):
    token = self.access_token()
    response = self.client.post(
      '/api/chais/',
      {'name': 'Kiwi Chai', 'type': 'KL', 'description': 'kiwi steeped with honey', 'image': chai_image()},
      HTTP_AUTHORIZATION=f'Bearer {token}',
    )
    self.assertEqual(response.status_code, 201)
    self.assertEqual(ChaiVariety.objects.count(), 2)

  def test_garbage_token_is_refused(self):
    response = self.client.post(
      '/api/chais/',
      {'name': 'Kiwi Chai', 'type': 'KL', 'image': chai_image()},
      HTTP_AUTHORIZATION='Bearer not.a.real.token',
    )
    self.assertEqual(response.status_code, 401)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ChaiAPITests(TestCase):
  def setUp(self):
    # DRF client, so format='json' really sends json
    self.client = APIClient()
    self.user = User.objects.create_user(username='ikrama', password='chai12345')
    self.masala = make_chai('Large Masala Tea', 'ML')
    self.ginger = make_chai('Small Ginger Tea', 'GR')
    self.store = Store.objects.create(name='Delhi Tea Store', location='Delhi')
    self.store.chai_varieties.add(self.masala, self.ginger)
    self.token = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'chai12345'}).json()['access']

  def auth(self):
    return {'HTTP_AUTHORIZATION': f'Bearer {self.token}'}

  def test_list_is_paginated(self):
    response = self.client.get('/api/chais/')
    self.assertEqual(response.status_code, 200)
    body = response.json()
    self.assertEqual(body['count'], 2)
    self.assertEqual(len(body['results']), 2)
    self.assertIn('next', body)
    self.assertIn('previous', body)

  def test_second_page(self):
    for i in range(4):
      make_chai(f'Extra Chai {i}')
    first = self.client.get('/api/chais/').json()
    self.assertEqual(len(first['results']), 5)
    self.assertEqual(first['count'], 6)
    second = self.client.get('/api/chais/?page=2').json()
    self.assertEqual(len(second['results']), 1)

  def test_detail(self):
    response = self.client.get(f'/api/chais/{self.masala.id}/')
    self.assertEqual(response.status_code, 200)
    self.assertEqual(response.json()['name'], 'Large Masala Tea')
    self.assertEqual(response.json()['type_label'], 'MASALA')

  def test_detail_404(self):
    self.assertEqual(self.client.get('/api/chais/9999/').status_code, 404)

  def test_store_count_comes_with_the_chai(self):
    response = self.client.get(f'/api/chais/{self.masala.id}/')
    self.assertEqual(response.json()['store_count'], 1)

  def test_filter_by_type(self):
    response = self.client.get('/api/chais/?type=ML')
    self.assertEqual(response.json()['count'], 1)
    self.assertEqual(response.json()['results'][0]['name'], 'Large Masala Tea')

  def test_filter_by_lowercase_type(self):
    self.assertEqual(self.client.get('/api/chais/?type=ml').json()['count'], 1)

  def test_unknown_type_is_400_not_500(self):
    response = self.client.get('/api/chais/?type=ZZ')
    self.assertEqual(response.status_code, 400)

  def test_search(self):
    response = self.client.get('/api/chais/?search=masala')
    self.assertEqual(response.json()['count'], 1)

  def test_ordering(self):
    response = self.client.get('/api/chais/?ordering=name')
    names = [chai['name'] for chai in response.json()['results']]
    self.assertEqual(names, ['Large Masala Tea', 'Small Ginger Tea'])

  def test_blank_name_is_rejected(self):
    response = self.client.post('/api/chais/', {'name': '   ', 'type': 'ML', 'image': chai_image()}, **self.auth())
    self.assertEqual(response.status_code, 400)
    self.assertIn('name', response.json())

  def test_bad_type_choice_is_rejected(self):
    response = self.client.post('/api/chais/', {'name': 'Rooibos', 'type': 'XX', 'image': chai_image()}, **self.auth())
    self.assertEqual(response.status_code, 400)
    self.assertIn('type', response.json())

  def test_missing_image_is_rejected(self):
    response = self.client.post('/api/chais/', {'name': 'Rooibos', 'type': 'ML'}, **self.auth())
    self.assertEqual(response.status_code, 400)
    self.assertIn('image', response.json())

  def test_update(self):
    response = self.client.patch(f'/api/chais/{self.ginger.id}/', {'description': 'ginger and honey'}, format='json', **self.auth())
    self.assertEqual(response.status_code, 200)
    self.ginger.refresh_from_db()
    self.assertEqual(self.ginger.description, 'ginger and honey')

  def test_delete(self):
    response = self.client.delete(f'/api/chais/{self.ginger.id}/', **self.auth())
    self.assertEqual(response.status_code, 204)
    self.assertFalse(ChaiVariety.objects.filter(id=self.ginger.id).exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class StoreAPITests(TestCase):
  def setUp(self):
    # DRF client, so format='json' really sends json
    self.client = APIClient()
    self.user = User.objects.create_user(username='ikrama', password='chai12345')
    self.masala = make_chai('Large Masala Tea', 'ML')
    self.ginger = make_chai('Small Ginger Tea', 'GR')
    self.jaipur = Store.objects.create(name='Jaipur tea store', location='Jaipur')
    self.jaipur.chai_varieties.add(self.ginger)
    self.delhi = Store.objects.create(name='Delhi Tea Store', location='Delhi')
    self.delhi.chai_varieties.add(self.masala, self.ginger)
    self.token = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'chai12345'}).json()['access']

  def test_list(self):
    response = self.client.get('/api/stores/')
    self.assertEqual(response.json()['count'], 2)

  def test_stores_serving_one_chai(self):
    response = self.client.get(f'/api/stores/?chai={self.ginger.id}')
    names = sorted(store['name'] for store in response.json()['results'])
    self.assertEqual(names, ['Delhi Tea Store', 'Jaipur tea store'])

  def test_bad_chai_param_is_400(self):
    self.assertEqual(self.client.get('/api/stores/?chai=abc').status_code, 400)

  def test_search_by_location(self):
    response = self.client.get('/api/stores/?search=Jaipur')
    self.assertEqual(response.json()['count'], 1)

  def test_create_store_with_chais(self):
    response = self.client.post(
      '/api/stores/',
      {'name': 'Mumbai Tea Store', 'location': 'Mumbai', 'chai_varieties': [self.masala.id]},
      format='json',
      HTTP_AUTHORIZATION=f'Bearer {self.token}',
    )
    self.assertEqual(response.status_code, 201)
    self.assertEqual(Store.objects.count(), 3)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ReviewAPITests(TestCase):
  def setUp(self):
    # DRF client, so format='json' really sends json
    self.client = APIClient()
    self.user = User.objects.create_user(username='ikrama', password='chai12345')
    self.other = User.objects.create_user(username='talha', password='chai12345')
    self.chai = make_chai()
    self.token = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'chai12345'}).json()['access']
    self.other_token = self.client.post('/api/token/', {'username': 'talha', 'password': 'chai12345'}).json()['access']

  def post_review(self, body, token=None):
    return self.client.post('/api/reviews/', body, format='json', HTTP_AUTHORIZATION=f'Bearer {token or self.token}')

  def test_review_takes_its_user_from_the_token(self):
    response = self.post_review({'chai': self.chai.id, 'rating': 4, 'comment': 'good with extra ginger'})
    self.assertEqual(response.status_code, 201)
    self.assertEqual(response.json()['username'], 'ikrama')
    self.assertEqual(ChaiReview.objects.first().user, self.user)

  def test_review_needs_a_token(self):
    response = self.client.post('/api/reviews/', {'chai': self.chai.id, 'rating': 4, 'comment': 'nice'}, format='json')
    self.assertEqual(response.status_code, 401)

  def test_rating_above_five_is_rejected(self):
    response = self.post_review({'chai': self.chai.id, 'rating': 6, 'comment': 'too good'})
    self.assertEqual(response.status_code, 400)
    self.assertIn('rating', response.json())

  def test_rating_below_one_is_rejected(self):
    response = self.post_review({'chai': self.chai.id, 'rating': 0, 'comment': 'cold'})
    self.assertEqual(response.status_code, 400)

  def test_blank_comment_is_rejected(self):
    response = self.post_review({'chai': self.chai.id, 'rating': 3, 'comment': '  '})
    self.assertEqual(response.status_code, 400)
    self.assertIn('comment', response.json())

  def test_review_on_a_missing_chai_is_400(self):
    response = self.post_review({'chai': 9999, 'rating': 3, 'comment': 'ghost chai'})
    self.assertEqual(response.status_code, 400)

  def test_reviews_for_one_chai(self):
    other_chai = make_chai('Medium Plain Tea', 'PL')
    self.post_review({'chai': self.chai.id, 'rating': 5, 'comment': 'best'})
    self.post_review({'chai': other_chai.id, 'rating': 2, 'comment': 'flat'})
    response = self.client.get(f'/api/reviews/?chai={self.chai.id}')
    self.assertEqual(response.json()['count'], 1)
    self.assertEqual(response.json()['results'][0]['rating'], 5)

  def test_only_the_owner_can_delete_a_review(self):
    review_id = self.post_review({'chai': self.chai.id, 'rating': 5, 'comment': 'best'}).json()['id']
    refused = self.client.delete(f'/api/reviews/{review_id}/', HTTP_AUTHORIZATION=f'Bearer {self.other_token}')
    self.assertEqual(refused.status_code, 403)
    allowed = self.client.delete(f'/api/reviews/{review_id}/', HTTP_AUTHORIZATION=f'Bearer {self.token}')
    self.assertEqual(allowed.status_code, 204)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class CertificateAPITests(TestCase):
  def setUp(self):
    # DRF client, so format='json' really sends json
    self.client = APIClient()
    self.user = User.objects.create_user(username='ikrama', password='chai12345')
    self.chai = make_chai()
    self.token = self.client.post('/api/token/', {'username': 'ikrama', 'password': 'chai12345'}).json()['access']

  def post_certificate(self, body):
    return self.client.post('/api/certificates/', body, format='json', HTTP_AUTHORIZATION=f'Bearer {self.token}')

  def test_create_certificate(self):
    response = self.post_certificate({
      'chai': self.chai.id,
      'certificate_number': 'CHAI-2026-001',
      'valid_until': (timezone.now() + timedelta(days=365)).isoformat(),
    })
    self.assertEqual(response.status_code, 201)
    self.assertEqual(ChaiCertificate.objects.count(), 1)

  def test_expiry_before_issue_date_is_rejected(self):
    response = self.post_certificate({
      'chai': self.chai.id,
      'certificate_number': 'CHAI-2026-002',
      'issued_date': timezone.now().isoformat(),
      'valid_until': (timezone.now() - timedelta(days=1)).isoformat(),
    })
    self.assertEqual(response.status_code, 400)
    self.assertIn('valid_until', response.json())

  def test_one_certificate_per_chai(self):
    body = {'chai': self.chai.id, 'certificate_number': 'CHAI-2026-003', 'valid_until': (timezone.now() + timedelta(days=30)).isoformat()}
    self.assertEqual(self.post_certificate(body).status_code, 201)
    second = self.post_certificate(body)
    self.assertEqual(second.status_code, 400)

  def test_read_is_open(self):
    ChaiCertificate.objects.create(chai=self.chai, certificate_number='CHAI-2026-004', valid_until=timezone.now() + timedelta(days=30))
    response = self.client.get('/api/certificates/')
    self.assertEqual(response.status_code, 200)
    self.assertEqual(response.json()['count'], 1)
