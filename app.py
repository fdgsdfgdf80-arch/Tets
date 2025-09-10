from flask import Flask, request, jsonify, render_template_string
from sqlalchemy.exc import SQLAlchemyError
from database import init_db
from models import db, Product, Order, OrderItem
import os
from dotenv import load_dotenv

# Загрузка переменных окружения из .env файла
load_dotenv()

# Инициализация приложения Flask
app = Flask(__name__)

# Инициализация базы данных
db = init_db(app)

@app.route('/')
def index():
    html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>API для работы с заказами</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 0; padding: 20px; line-height: 1.6; }
            h1 { color: #333; }
            .container { max-width: 800px; margin: 0 auto; }
            pre { background-color: #f4f4f4; padding: 10px; border-radius: 5px; overflow-x: auto; }
            .endpoint { margin-bottom: 20px; border-left: 3px solid #2196F3; padding-left: 15px; }
            .method { font-weight: bold; color: #2196F3; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>API для работы с заказами</h1>
            <p>Это REST API сервис для управления заказами. Доступны следующие эндпоинты:</p>
            
            <div class="endpoint">
                <h3>Добавление товара в заказ</h3>
                <p><span class="method">POST</span> /api/orders/{order_id}/items</p>
                <p>Пример запроса:</p>
                <pre>{
  "product_id": 1,
  "quantity": 5
}</pre>
                <p>Пример ответа:</p>
                <pre>{
  "message": "Товар успешно добавлен в заказ",
  "order_id": 1,
  "product_id": 1,
  "quantity": 5
}</pre>
            </div>
        </div>
    </body>
    </html>
    '''
    return render_template_string(html)

@app.route('/api/orders/<int:order_id>/items', methods=['POST'])
def add_product_to_order(order_id):
    """
    Добавление товара в заказ
    ---
    parameters:
      - name: order_id
        in: path
        type: integer
        required: true
        description: ID заказа
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - product_id
            - quantity
          properties:
            product_id:
              type: integer
              description: ID товара
            quantity:
              type: integer
              description: Количество товара
    responses:
      200:
        description: Товар успешно добавлен в заказ
      400:
        description: Ошибка в запросе
      404:
        description: Заказ или товар не найден
      409:
        description: Недостаточно товара на складе
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        # Получение данных из запроса
        data = request.get_json()
        
        if not data or 'product_id' not in data or 'quantity' not in data:
            return jsonify({
                'error': 'Необходимо указать product_id и quantity'
            }), 400
        
        product_id = data['product_id']
        quantity = data['quantity']
        
        # Проверка корректности данных
        if not isinstance(product_id, int) or not isinstance(quantity, int) or quantity <= 0:
            return jsonify({
                'error': 'Некорректные данные. product_id должен быть целым числом, quantity должен быть положительным целым числом'
            }), 400
        
        # Проверка существования заказа
        order = Order.query.get(order_id)
        if not order:
            return jsonify({
                'error': f'Заказ с ID {order_id} не найден'
            }), 404
        
        # Проверка существования товара
        product = Product.query.get(product_id)
        if not product:
            return jsonify({
                'error': f'Товар с ID {product_id} не найден'
            }), 404
        
        # Проверка наличия товара на складе
        if product.quantity < quantity:
            return jsonify({
                'error': f'Недостаточно товара на складе. Доступно: {product.quantity}, запрошено: {quantity}'
            }), 409
        
        # Проверка, есть ли уже этот товар в заказе
        order_item = OrderItem.query.filter_by(order_id=order_id, product_id=product_id).first()
        
        if order_item:
            # Если товар уже есть в заказе, увеличиваем количество
            order_item.quantity += quantity
        else:
            # Если товара нет в заказе, создаем новую позицию
            order_item = OrderItem(
                order_id=order_id,
                product_id=product_id,
                quantity=quantity,
                price=product.price
            )
            db.session.add(order_item)
        
        # Уменьшаем количество товара на складе
        product.quantity -= quantity
        
        # Сохраняем изменения в базе данных
        db.session.commit()
        
        return jsonify({
            'message': 'Товар успешно добавлен в заказ',
            'order_id': order_id,
            'product_id': product_id,
            'quantity': order_item.quantity
        }), 200
        
    except SQLAlchemyError as e:
        # Откат транзакции в случае ошибки
        db.session.rollback()
        return jsonify({
            'error': f'Ошибка базы данных: {str(e)}'
        }), 500
    except Exception as e:
        # Обработка других ошибок
        return jsonify({
            'error': f'Внутренняя ошибка сервера: {str(e)}'
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Ресурс не найден'
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({
        'error': 'Метод не разрешен'
    }), 405

@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({
        'error': 'Внутренняя ошибка сервера'
    }), 500

if __name__ == '__main__':
    # Создание всех таблиц в базе данных (только для разработки)
    with app.app_context():
        db.create_all()
    
    # Запуск приложения
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)), debug=os.getenv('DEBUG', 'False').lower() == 'true')