import tempfile
from decimal import Decimal
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .importer import PLACEHOLDER_IMAGE
from .models import Brand, Category, Perfume


class BrandModelTest(TestCase):

    def test_brand_creation(self):
        brand = Brand.objects.create(name='Dior')
        self.assertEqual(brand.name, 'Dior')

    def test_brand_string_representation(self):
        brand = Brand.objects.create(name='Dior')
        self.assertEqual(str(brand), 'Dior')


class CategoryModelTest(TestCase):

    def test_category_creation(self):
        category = Category.objects.create(name='Men')
        self.assertEqual(category.name, 'Men')

    def test_category_string_representation(self):
        category = Category.objects.create(name='Men')
        self.assertEqual(str(category), 'Men')


class PerfumeModelTest(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(name='Dior')
        self.category = Category.objects.create(name='Men')

        self.perfume = Perfume.objects.create(
            name='Sauvage',
            brand=self.brand,
            description='Fresh and woody fragrance',
            price=Decimal('85.00'),
            rrp=Decimal('100.00'),
            size_ml=100,
            launch_year=2015,
            image='perfume_images/test.jpg'
        )

        self.perfume.category.add(self.category)

    def test_perfume_creation(self):
        self.assertEqual(self.perfume.name, 'Sauvage')
        self.assertEqual(self.perfume.price, Decimal('85.00'))
        self.assertEqual(self.perfume.size_ml, 100)

    def test_perfume_string_representation(self):
        self.assertEqual(str(self.perfume), 'Sauvage')

    def test_perfume_brand_relationship(self):
        self.assertEqual(self.perfume.brand, self.brand)

    def test_perfume_category_relationship(self):
        self.assertIn(self.category, self.perfume.category.all())

    def test_perfume_absolute_url(self):
        self.assertEqual(
            self.perfume.get_absolute_url(),
            reverse('perfumes:product_detail', args=[self.perfume.id])
        )


class CatalogueViewsTest(TestCase):

    def setUp(self):
        self.brand = Brand.objects.create(name='Dior')
        self.other_brand = Brand.objects.create(name='Chanel')

        self.men = Category.objects.create(name='Men')
        self.women = Category.objects.create(name='Women')

        self.sauvage = Perfume.objects.create(
            name='Sauvage',
            brand=self.brand,
            description='Fresh woody fragrance',
            price=Decimal('85.00'),
            size_ml=100,
            image=self.create_test_image()
        )
        self.sauvage.category.add(self.men)

        self.chanel = Perfume.objects.create(
            name='Chanel No 5',
            brand=self.other_brand,
            description='Floral fragrance',
            price=Decimal('120.00'),
            size_ml=100,
            image=self.create_test_image()
        )
        self.chanel.category.add(self.women)

    def test_catalogue_page_loads(self):
        response = self.client.get(reverse('perfumes:all_products'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'perfumes/category.html')

    def test_catalogue_displays_products(self):
        response = self.client.get(reverse('perfumes:all_products'))

        self.assertContains(response, 'Sauvage')
        self.assertContains(response, 'Chanel No 5')

    def test_search_by_name(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': 'Sauvage'}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_search_by_description(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': 'Floral'}
        )

        self.assertContains(response, 'Chanel No 5')
        self.assertNotContains(response, 'Sauvage')

    def test_filter_by_brand(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'brand': self.brand.id}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_filter_by_category(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'category': self.men.id}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_filter_by_price_range(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'min_price': '80', 'max_price': '100'}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_invalid_price_range_resets_to_default(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'min_price': '200', 'max_price': '100'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sauvage')
        self.assertContains(response, 'Chanel No 5')

    def test_category_page_loads(self):
        response = self.client.get(
            reverse('perfumes:products_by_category', args=[self.men.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['category'], self.men)

    def test_invalid_category_returns_404(self):
        response = self.client.get(
            reverse('perfumes:products_by_category', args=[9999])
        )

        self.assertEqual(response.status_code, 404)

    def test_product_detail_page_loads(self):
        response = self.client.get(
            reverse('perfumes:product_detail', args=[self.sauvage.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'perfumes/product.html')
        self.assertEqual(response.context['perfume'], self.sauvage)

    def test_invalid_product_returns_404(self):
        response = self.client.get(
            reverse('perfumes:product_detail', args=[9999])
        )

        self.assertEqual(response.status_code, 404)

    def test_catalogue_pagination(self):
        for i in range(7):
            perfume = Perfume.objects.create(
                name=f'Perfume {i}',
                brand=self.brand,
                description='Test fragrance',
                price=Decimal('50.00'),
                size_ml=50,
                image=self.create_test_image()
            )
            perfume.category.add(self.men)

        response = self.client.get(reverse('perfumes:all_products'))

        self.assertEqual(len(response.context['perfumes']), 6)
        self.assertTrue(response.context['page_obj'].has_next())
        
    def create_test_image(self):
        image = Image.new('RGB', (100, 100), color='red')
        image_io = BytesIO()
        image.save(image_io, format='JPEG')

        return SimpleUploadedFile(
            name='test.jpg',
            content=image_io.getvalue(),
            content_type='image/jpeg'
        )
        
class SearchAndDiscoveryTesting(CatalogueViewsTest):

    def test_search_is_case_insensitive(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': 'SAUVAGE'}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_search_trims_whitespace(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': '  Sauvage  '}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_search_with_no_results(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': 'NonexistentPerfume'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['perfumes']), 0)

    def test_multiple_brands_filter(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'brand': [self.brand.id, self.other_brand.id]}
        )

        self.assertContains(response, 'Sauvage')
        self.assertContains(response, 'Chanel No 5')

    def test_multiple_categories_filter(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'category': [self.men.id, self.women.id]}
        )

        self.assertContains(response, 'Sauvage')
        self.assertContains(response, 'Chanel No 5')

    def test_search_and_brand_filter_combined(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': 'fragrance', 'brand': self.brand.id}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_price_range_includes_boundaries(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'min_price': '85', 'max_price': '85'}
        )

        self.assertContains(response, 'Sauvage')
        self.assertNotContains(response, 'Chanel No 5')

    def test_invalid_price_input_resets_to_default(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'min_price': 'invalid', 'max_price': '100'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['min_price'], '0')
        self.assertEqual(response.context['max_price'], '500')

    def test_negative_price_resets_to_default(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'min_price': '-10', 'max_price': '100'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sauvage')
        self.assertContains(response, 'Chanel No 5')

    def test_invalid_page_number_returns_first_page(self):
        response = self.client.get(
            reverse('perfumes:all_products'),
            {'page': 'invalid'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 1)

    def test_search_pagination_only_contains_matching_products(self):
        for i in range(7):
            perfume = Perfume.objects.create(
                name=f'Sauvage Edition {i}',
                brand=self.brand,
                description='Fresh fragrance',
                price=Decimal('50.00'),
                size_ml=50,
                image=self.create_test_image()
            )
            perfume.category.add(self.men)

        response = self.client.get(
            reverse('perfumes:all_products'),
            {'q': 'Sauvage', 'page': 2}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertTrue(
            all(
                'Sauvage' in perfume.name
                for perfume in response.context['perfumes']
            )
        )


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class PerfumeImportTest(TestCase):

    HEADER = 'name,brand,categories,description,price,size_ml,rrp,image\n'
    SAUVAGE = 'Sauvage,Dior,Men|Unisex,Fresh and woody,85.00,100,100.00,\n'

    def setUp(self):
        self.url = reverse('admin:perfumes_perfume_import')
        self.admin_user = get_user_model().objects.create_superuser(
            username='boss', password='pass12345'
        )
        self.client.force_login(self.admin_user)

    def upload(self, content):
        if isinstance(content, str):
            content = content.encode()

        return self.client.post(self.url, {
            'csv_file': SimpleUploadedFile('perfumes.csv', content)
        })

    def test_import_creates_perfume_brand_and_categories(self):
        response = self.upload(self.HEADER + self.SAUVAGE)

        self.assertRedirects(
            response, reverse('admin:perfumes_perfume_changelist')
        )
        perfume = Perfume.objects.get()
        self.assertEqual(perfume.brand.name, 'Dior')
        self.assertEqual(perfume.price, Decimal('85.00'))
        self.assertEqual(perfume.rrp, Decimal('100.00'))
        self.assertEqual(perfume.image.name, PLACEHOLDER_IMAGE)
        self.assertEqual(
            set(perfume.category.values_list('name', flat=True)),
            {'Men', 'Unisex'}
        )

    def test_import_again_updates_and_keeps_image(self):
        self.upload(self.HEADER + self.SAUVAGE)
        Perfume.objects.update(image='perfume_images/mine.jpg')

        self.upload(
            self.HEADER + 'sauvage,DIOR,Men,Fresh and woody,79.00,100,,\n'
        )

        perfume = Perfume.objects.get()
        self.assertEqual(perfume.price, Decimal('79.00'))
        self.assertEqual(perfume.rrp, Decimal('100.00'))
        self.assertEqual(perfume.image.name, 'perfume_images/mine.jpg')
        self.assertEqual(Brand.objects.count(), 1)

    def test_different_sizes_are_separate_perfumes(self):
        self.upload(
            self.HEADER + self.SAUVAGE
            + 'Sauvage,Dior,Men,Fresh and woody,60.00,60,,\n'
        )

        self.assertEqual(Perfume.objects.count(), 2)

    def test_one_bad_row_imports_nothing(self):
        bad_rows = [
            'Eros,Versace,Men,Minty,free,100,,\n',
            'Eros,Versace,Men,Minty,NaN,100,,\n',
            'Eros,Versace,Men,Minty,-5,100,,\n',
            'Eros,Versace,Men,Minty,50.00,100ml,,\n',
            'Eros,Versace,,Minty,50.00,100,,\n',
            'Eros,Versace,Men,Minty,50.00,100,,missing.jpg\n',
            'Eros,Versace,Men,Minty,50.00,100,,../secret.jpg\n',
            'Eros,Versace,Men,Minty, fresh,50.00,100,,\n',
            self.SAUVAGE,
        ]

        for bad_row in bad_rows:
            with self.subTest(row=bad_row):
                response = self.upload(self.HEADER + self.SAUVAGE + bad_row)

                self.assertContains(response, 'Line 3')
                self.assertEqual(Perfume.objects.count(), 0)
                self.assertEqual(Brand.objects.count(), 0)

    def test_unusable_files_are_rejected(self):
        for content in ['name,brand\nSauvage,Dior\n', self.HEADER, b'\xff\xfe']:
            with self.subTest(content=content):
                response = self.upload(content)

                self.assertContains(response, 'Nothing was imported')

    def test_sample_file_imports(self):
        sample = settings.BASE_DIR / 'sample_data' / 'perfumes_sample.csv'

        self.upload(sample.read_bytes())

        self.assertEqual(Perfume.objects.count(), 8)

    def test_staff_without_permission_cannot_import(self):
        staff = get_user_model().objects.create_user(
            username='staff', password='pass12345', is_staff=True
        )
        self.client.force_login(staff)

        response = self.upload(self.HEADER + self.SAUVAGE)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Perfume.objects.count(), 0)

    def test_import_button_is_on_the_perfume_list(self):
        response = self.client.get(
            reverse('admin:perfumes_perfume_changelist')
        )

        self.assertContains(response, self.url)
