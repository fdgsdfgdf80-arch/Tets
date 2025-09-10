import unittest
import json
from app import app
from models import db, Category, Product, Customer, Order, OrderItem

class OrderAPITestCase(unittest.TestCase):
    def setUp(self):
        # Настройка тестового окружения
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = app.test_client()
        
        with app.app_context():
            # Создание таблиц в тестовой базе данных
            db.create_all()
            
            # Создание тестовых данных
            # Категории
            category = Category(name='Тестовая категория')
            db.session.add(category)
            db.session.commit()
            
            # Товары
            product = Product(name='Тестовый товар', quantity=10, price=100.00, category_id=category.id)
            db.session.add(product)
            db.session.commit()
            
            # Клиенты
            customer = Customer(name='Тестовый клиент', address='Тестовый адрес')
            db.session.add(customer)
            db.session.commit()
            
            # Заказы
            order = Order(customer_id=customer.id)
            db.session.add(order)
            db.session.commit()
    
    def tearDown(self):
        # Очистка после тестов
        with app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_add_product_to_order_success(self):
        # Тест успешного добавления товара в заказ
        with app.app_context():
            response = self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 1, 'quantity': 5}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 200)
            self.assertEqual(data['message'], 'Товар успешно добавлен в заказ')
            self.assertEqual(data['order_id'], 1)
            self.assertEqual(data['product_id'], 1)
            self.assertEqual(data['quantity'], 5)
            
            # Проверка, что количество товара на складе уменьшилось
            product = Product.query.get(1)
            self.assertEqual(product.quantity, 5)
    
    def test_add_product_to_order_insufficient_quantity(self):
        # Тест добавления товара с недостаточным количеством на складе
        with app.app_context():
            response = self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 1, 'quantity': 15}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 409)
            self.assertTrue('Недостаточно товара на складе' in data['error'])
    
    def test_add_product_to_order_nonexistent_order(self):
        # Тест добавления товара в несуществующий заказ
        with app.app_context():
            response = self.client.post(
                '/api/orders/999/items',
                data=json.dumps({'product_id': 1, 'quantity': 5}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 404)
            self.assertTrue('Заказ с ID 999 не найден' in data['error'])
    
    def test_add_product_to_order_nonexistent_product(self):
        # Тест добавления несуществующего товара в заказ
        with app.app_context():
            response = self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 999, 'quantity': 5}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 404)
            self.assertTrue('Товар с ID 999 не найден' in data['error'])
    
    def test_add_product_to_order_invalid_data(self):
        # Тест добавления товара с некорректными данными
        with app.app_context():
            response = self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 'invalid', 'quantity': -5}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 400)
            self.assertTrue('Некорректные данные' in data['error'])
    
    def test_add_product_to_order_missing_data(self):
        # Тест добавления товара с отсутствующими данными
        with app.app_context():
            response = self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 1}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 400)
            self.assertTrue('Необходимо указать product_id и quantity' in data['error'])
    
    def test_add_existing_product_to_order(self):
        # Тест добавления уже существующего товара в заказ (должно увеличиться количество)
        with app.app_context():
            # Сначала добавляем товар в заказ
            self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 1, 'quantity': 3}),
                content_type='application/json'
            )
            
            # Затем добавляем тот же товар еще раз
            response = self.client.post(
                '/api/orders/1/items',
                data=json.dumps({'product_id': 1, 'quantity': 2}),
                content_type='application/json'
            )
            
            data = json.loads(response.data)
            
            self.assertEqual(response.status_code, 200)
            self.assertEqual(data['quantity'], 5)  # 3 + 2 = 5
            
            # Проверка, что количество товара на складе уменьшилось правильно
            product = Product.query.get(1)
            self.assertEqual(product.quantity, 5)  # 10 - 3 - 2 = 5

if __name__ == '__main__':
    unittest.main()