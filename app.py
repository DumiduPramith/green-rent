import json

import click
from flask import Flask, g, request, jsonify, send_from_directory
from flask_cors import CORS
from flask.json import JSONEncoder
from database.creation import DatabaseCreate
from database.initial_data import InitialData
from database.mock_data import MockData
from flask_bcrypt import Bcrypt
from zipfile import ZipFile
import os, io, glob
from PIL import Image
from datetime import date
from functools import wraps
from itsdangerous import BadSignature, URLSafeTimedSerializer
from logger import set_logger


class CustomJSONEncoder(JSONEncoder):
    def default(self, obj):
        try:
            if isinstance(obj, date):
                return obj.isoformat()
            iterable = iter(obj)
        except TypeError:
            pass
        else:
            return list(iterable)
        return JSONEncoder.default(self, obj)


class DatabaseConfig(DatabaseCreate, InitialData, MockData):
    def delete_all_tables(self):
        sql = """
        SELECT name FROM sqlite_master WHERE type='table'
        """
        data = self.get_data(sql)
        for table in data:
            table = table[0]
            q = f"""DROP TABLE IF EXISTS {table}"""
            self.run_query(q)


logger = set_logger(__name__)
db = DatabaseConfig()
db.run()
db.initial_run()
db.mock_run()

app = Flask(__name__, static_folder='static')
bcrypt = Bcrypt(app)
app.json_encoder = CustomJSONEncoder
app.config['UPLOAD_FOLDER'] = 'static'
app.config['AD_IMAGES'] = 'static/images'
app.config['ALLOWED_EXTENSIONS'] = set(['jpg', 'jpeg', 'png', 'gif'])
CORS(app)
# without SECRET_KEY set, everyone has to log in again after a restart
token_serializer = URLSafeTimedSerializer(os.environ.get('SECRET_KEY') or os.urandom(32), salt='login')
TOKEN_MAX_AGE = 7 * 24 * 60 * 60


def get_current_user():
    token = request.headers.get('Authorization', '').replace('Bearer ', '', 1)
    try:
        user_id = token_serializer.loads(token, max_age=TOKEN_MAX_AGE)
    except BadSignature:
        return None
    sql = """
    SELECT u.userId, COALESCE(a.isAdmin, 0) FROM user u
    LEFT JOIN administrator a ON a.userId = u.userId
    WHERE u.userId = ? AND u.isUser = 1
    """
    rows = db.get_data(sql, (user_id,))
    return {"userId": rows[0][0], "isAdmin": bool(rows[0][1])} if rows else None


def failure(message, code):
    return jsonify({"success": False, "message": message}), code


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        g.user = get_current_user()
        if g.user is None:
            return failure("Login required", 401)
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if not g.user['isAdmin']:
            return failure("Admin only", 403)
        return view(*args, **kwargs)

    return wrapper


def can_edit_ad(ad_id):
    sql = "SELECT 1 FROM advertisement WHERE advertiseId = ? AND (userId = ? OR ?)"
    return bool(db.get_data(sql, (ad_id, g.user['userId'], g.user['isAdmin'])))


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1] in app.config['ALLOWED_EXTENSIONS']


@app.route('/api/get/brand-names')
def get_brand_name_by_type():
    type = request.args.get('type')
    sql = """
    SELECT brandId, brandName, vehicleType 
    FROM brand WHERE vehicleType = ?
    """
    raw_data = db.get_data(sql, (type,))
    data = [{"brandId": row[0], "brandName": row[1], "vehicleType": row[2]} for row in raw_data]

    return jsonify(data)


@app.route("/api/get/insurance-companies")
def get_insurance_companies():
    sql = f"""
        SELECT * 
        FROM insuranceCompany
        """
    raw_data = db.get_data(sql)
    data = [{"companyId": row[0], "name": row[1]} for row in raw_data]
    return jsonify(data)


@app.route("/api/get/districts")
def get_districts():
    sql = """
    SELECT * FROM districts
    """
    raw_data = db.get_data(sql)
    data = [{"value": row[0], "viewValue": row[1]} for row in raw_data]
    return jsonify(data), 200


@app.route("/api/get/ad-count")
def get_ad_count():
    sql = """
    SELECT type, COUNT(*) AS count
    FROM vehicle
    WHERE type IN ('car', 'bus','lorry','van','bike')
    GROUP BY type;
    """
    raw_data = db.get_data(sql)
    data = {
        'car': 0,
        'bus': 0,
        'lorry': 0,
        'van': 0,
        'bike': 0
    }
    for item in raw_data:
        data[item[0]] = item[1]

    return jsonify(data), 200


@app.route("/api/get/user/<int:user_id>")
def get_user_data(user_id):
    sql = """
    SELECT b.username, b.address, b.mobile, b.email FROM baseUser b 
    JOIN user u ON b.userId = u.userId 
    WHERE b.userId = ? AND u.isUser = 1
    """
    try:
        raw_data = db.get_data(sql, (user_id,))[0]
    except IndexError:
        logger.info('User Not Available')
        logger.debug(' '.join(['sql query:-', sql]))
        return jsonify({
            "success": False,
            "message": "User Not Available"
        }), 404
    logger.info('Response send. code: 200')
    return jsonify({
        'username': raw_data[0],
        'address': raw_data[1],
        'mobile': raw_data[2],
        'email': raw_data[3]
    }), 200


@app.route("/api/get/ads/<int:user_id>")
def get_user_ads(user_id):
    user = get_current_user()
    is_owner = user is not None and user['userId'] == user_id
    sql_advertisement = """
    SELECT advertiseId,title,rate,rateDuration,mainImage,userId,status from advertisement 
    WHERE userId = ? AND (status = 1 OR ?)
    """
    raw_advertisements = db.get_data(sql_advertisement, (user_id, is_owner))
    sql_user = """
    SELECT b.username FROM baseUser b 
    JOIN user u ON b.userId = u.userId 
    WHERE b.userId = ? AND u.isUser = 1
    """
    try:
        raw_user_data = db.get_data(sql_user, (user_id,))[0]
    except IndexError:
        logger.debug(' '.join(['User not found']))
        return jsonify({
            "success": False,
            "message": "User Not Available"
        }), 404
    data = [
        {
            "username": raw_user_data[0],
            "user_id": user_id,
            "profile_picture": 'http://localhost:' + request.environ.get(
                'SERVER_PORT') + '/static/profilePictures/propic.png',
            "title": row[1],
            "ad_image": 'http://localhost:' + request.environ.get(
                'SERVER_PORT') + '/'.join(['/static', 'images', str(row[0]), 'image0.jpg']),
            "rate": row[2],
            "duration": row[3],
            "ad_id": row[0],
            "status": row[6] if is_owner else -1
        }
        for row in raw_advertisements
    ]
    if data == []:
        logger.debug('No ads Available')
        return jsonify({
            "success": False,
            "message": "No ads Available"
        }), 404
    logger.debug(' '.join([str(user_id), ': Ads responded']))
    return jsonify(data)


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    role = data.get('role')
    username = data.get('username')
    mobile = data.get('mobile')
    address = data.get('address')
    email = data.get('email')
    password = data.get('password')
    if (not role or not username or not mobile or not address or not email or not password):
        logger.debug('error: Missing required fields')
        return jsonify({'error': 'Missing required fields'}), 400
    if role != 'user':
        return failure("Invalid role", 400)
    user_data = db.get_data("SELECT 1 FROM baseUser WHERE email = ?", (email,))
    if len(user_data) != 0:
        logger.debug('User Already Exists')
        return jsonify({'error': 'User Aleady Exist'}), 409
    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    sql = """
    INSERT INTO baseUser(username, mobile, address, email, password)
    VALUES(?, ?, ?, ?, ?)
    """
    db.run_query(sql, (username, mobile, address, email, hashed_password))
    db.run_query("INSERT INTO user(userId) VALUES(?)", (db.get_last_row_id(),))
    logger.info(' '.join(['new account created', 'User name:- ', username]))
    return jsonify({
        "success": True,
        "message": "Account Create Success"
    }), 200


@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    role = data.get('role')
    email = data.get('email')
    password = data.get('password')
    if (not role or not email or not password):
        logger.debug('error: Missing required fields')
        return jsonify({'error': 'Missing required fields'}), 400
    sql = """
    SELECT b.password, b.userId, b.username, COALESCE(a.isAdmin, 0) FROM baseUser b 
    JOIN user u ON b.userId = u.userId 
    LEFT JOIN administrator a ON a.userId = b.userId
    WHERE b.email = ? AND u.isUser = 1
    """
    raw_data = db.get_data(sql, (email,))
    if not raw_data or not bcrypt.check_password_hash(raw_data[0][0], str(password)):
        logger.info(' '.join([str(email), 'Login Failed']))
        return failure("Login failure", 401)
    _, userId, username, isAdmin = raw_data[0]
    logger.info(" ".join([username, 'Login Success']))
    return jsonify({
        "success": True,
        "message": "Login Success",
        "token": token_serializer.dumps(userId),
        "user": {
            "userId": userId,
            "userName": username,
            "isAdmin": bool(isAdmin)
        }
    }), 200


@app.route('/api/post-ad', methods=['POST'])
@login_required
def post_ad():
    vehicle_form = request.files['vehicle']
    insurance_form = request.files['insurance']
    details_form = request.files['details']
    file = request.files['files']
    if (not vehicle_form or not insurance_form or not details_form):
        logger.debug('error Missing required fields')
        return jsonify({'error': 'Missing required fields'}), 400
    vehicle_form_content = json.loads(vehicle_form.read())
    insurance_form_content = json.loads(insurance_form.read())
    details_form_content = json.loads(details_form.read())
    type = vehicle_form_content['type']
    transmissionMethod = vehicle_form_content['transmission']
    brandId = vehicle_form_content['brand']
    phone = details_form_content['phone']
    district = details_form_content['district']
    try:
        db.execute('BEGIN')
        if (vehicle_form_content['type'] == 'car'):
            withDriver = details_form_content['driver']
            withAc = details_form_content['ac']
            noOfPassengers = details_form_content['passengers']
            vehicle_sql = """
            INSERT INTO vehicle(type,transmissionMethod,withDriver,withAc,noOfPassengers,brandId) VALUES(
            ?,?,?,?,?,?
            )
            """
            db.execute(vehicle_sql, (type, transmissionMethod, withDriver, withAc, noOfPassengers, brandId))
        elif vehicle_form_content['type'] == 'bike':

            engineCapacity = details_form_content['enginecapacity']
            vehicle_sql = """
                    INSERT INTO vehicle(type,transmissionMethod,engineCapacity,brandId) VALUES(
                    ?,?,?,?
                    )
                    """
            db.execute(vehicle_sql, (type, transmissionMethod, engineCapacity, brandId))
        elif vehicle_form_content['type'] == 'lorry':
            withDriver = details_form_content['driver']
            maxWeight = details_form_content['weight']
            vehicle_sql = """
                INSERT INTO vehicle(type,transmissionMethod,withDriver,maxWeight,brandId) VALUES(
                ?,?,?,?,?
                )
                """
            db.execute(vehicle_sql, (type, transmissionMethod, withDriver, maxWeight, brandId))
        elif vehicle_form_content['type'] == 'bus':
            withDriver = details_form_content['driver']
            withAc = details_form_content['ac']
            seats = details_form_content['seats']
            vehicle_sql = """
                INSERT INTO vehicle(type,transmissionMethod,withDriver,withAc,noOfSeats,brandId) VALUES(
                ?,?,?,?,?,?
                )
                """
            db.execute(vehicle_sql, (type, transmissionMethod, withDriver, withAc, seats, brandId))
        elif vehicle_form_content['type'] == 'van':
            withDriver = details_form_content['driver']
            withAc = details_form_content['ac']
            noOfPassengers = details_form_content['passengers']
            vehicle_sql = """
                INSERT INTO vehicle(type,transmissionMethod,withDriver,withAc,noOfPassengers,brandId) VALUES(
                ?,?,?,?,?,?
                )
                """
            db.execute(vehicle_sql, (type, transmissionMethod, withDriver, withAc, noOfPassengers, brandId))
        else:
            db.rollback()
            logger.debug(' '.join([vehicle_form_content['type'], ': Not Valid vehicle type']))
            return jsonify({
                "success": False,
                "message": "Not Valid Vehicle Type"
            }), 404

        vehicleId = db.get_last_row_id()
        title = details_form_content['title']
        rate = details_form_content['rate']
        duration = details_form_content['duration']
        description = details_form_content['description']
        userId = g.user['userId']
        sql = """
        INSERT INTO advertisement(title,rate,rateDuration,description,userId,vehicleId,mainImage,phone,districtId) VALUES(
        ?,?,?,?,?,?,'image0.jpg',?,?)    
        """
        db.execute(sql, (title, rate, duration, description, userId, vehicleId, phone, district))
        adId = db.get_last_row_id()
        insuranceType = insurance_form_content['insuranceType']
        collisonCoverage = insurance_form_content['collisonCoverage']
        bodyCoverage = insurance_form_content['bodyCoverage']
        medicalCoverage = insurance_form_content['medicalCoverage']
        insurance_sql = """
        INSERT INTO insurance(insuranceType,collisonCoverage,bodyCoverage,medicalCoverage,vehicleId) VALUES(
        ?,?,?,?,?
        )
        """
        db.execute(insurance_sql, (insuranceType, collisonCoverage, bodyCoverage, medicalCoverage, vehicleId))

        temp_dir = os.path.join(os.getcwd(), app.config['AD_IMAGES'], str(adId))
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
        # with ZipFile(file, 'r') as zip_ref:
        #     zip_ref.extractall(temp_dir)
        with ZipFile(file, 'r') as zip_ref:
            for name in zip_ref.namelist():
                if name.endswith('.jpg') or name.endswith('.png'):
                    # Open the image file with Pillow
                    with zip_ref.open(name) as image_file:
                        image_bytes = io.BytesIO(image_file.read())
                        image = Image.open(image_bytes)

                        # Resize the image to a default size
                        default_size = (750, 600)
                        image.thumbnail(default_size)

                        # Save the resized image to a new file
                        filename = os.path.join(temp_dir, os.path.basename(name))
                        image.save(filename)
        db.commit()
        logger.info(' '.join(['vehicle id:-', str(vehicleId), 'Post-ad Success']))
        return jsonify({
            "success": True,
            "message": "Post-ad Success"
        }), 200
    except:
        db.rollback()
        return jsonify({
            "success": False,
            "message": "Post-ad Unsuccessful"
        }), 200


@app.route('/api/get/ad-details/<int:ad_id>')
def get_adverisement_details(ad_id):
    sql = """
    SELECT ad.status,ad.title,ad.rate,ad.rateDuration,ad.createdAt,ad.description,ad.userId,ad.vehicleId,ad.phone, districts.district 
    FROM advertisement ad
    JOIN districts ON ad.districtId = districts.districtId  
    WHERE ad.advertiseId = ?
    """
    try:
        raw_data = db.get_data(sql, (ad_id,))[0]
    except IndexError:
        logger.debug(' '.join([str(ad_id), ':- Advertisement not available']))
        return jsonify({
            "success": False,
            "message": "Advertisement not available"
        }), 404
    if raw_data[0] != 1:
        logger.debug(' '.join([str(ad_id), ':- Advertise Inactive']))
        return jsonify({
            "success": False,
            "message": "Advertise Inactive"
        }), 404
    dir_path = os.path.join(os.getcwd(), app.config['AD_IMAGES'], str(ad_id))
    if os.path.exists(dir_path):
        # Get a list of all image files in the directory
        image_files = glob.glob(os.path.join(dir_path, '*.jpg')) + glob.glob(
            os.path.join(dir_path, '*.jpeg')) + glob.glob(os.path.join(dir_path, '*.png'))

        image_files = ['/'.join([''.join(['http://localhost:', request.environ.get(
            'SERVER_PORT')]), app.config['AD_IMAGES'], str(ad_id), os.path.basename(file)]) for file in image_files]

    else:
        logger.debug('Advertise Images Path Not Available')
        return jsonify({
            "success": False,
            "message": "Advertise Images Path Not available"
        }), 404

    data = {
        "adId": ad_id,
        "title": raw_data[1],
        "rate": raw_data[2],
        "rateDuration": raw_data[3],
        "createdAt": raw_data[4],
        "description": raw_data[5],
        "userId": raw_data[6],
        "vehicleId": raw_data[7],
        "phone": raw_data[8],
        "district": raw_data[9],
        "images": image_files
    }
    return jsonify(data)


@app.route('/api/get/search')
def get_search_results():
    query = request.args.get('search')
    district = request.args.get('district')
    params = [f'%{query}%'] * 3
    if query is not None and district is not None:
        search_sql = """
            SELECT a.advertiseId,a.title,a.rate,a.rateDuration,a.mainImage,a.userId from advertisement a
            JOIN districts d ON  a.districtId = d.districtId
            JOIN vehicle v ON a.vehicleId = v.vehicleId
            WHERE (a.title LIKE ?
            OR a.description LIKE ? 
            OR v.type LIKE ?) 
            AND d.district = ?
            AND a.status = 1
            ORDER BY a.createdAt DESC;
            """
        params.append(district)
    else:
        search_sql = """
        SELECT advertiseId,title,rate,rateDuration,mainImage,userId from advertisement a 
        JOIN vehicle v ON a.vehicleId = v.vehicleId 
        WHERE (title LIKE ?
        OR description LIKE ? 
        OR v.type LIKE ?)
        AND a.status = 1
        ORDER BY createdAt DESC;
        """
    raw_advertisements = db.get_data(search_sql, params)
    sql_user = """
        SELECT b.username FROM baseUser b 
        JOIN user u ON b.userId = u.userId 
        WHERE b.userId = ? AND u.isUser = 1
        """
    data = []
    for row in raw_advertisements:
        userId = row[5]
        try:
            raw_user_data = db.get_data(sql_user, (userId,))[0]
        except IndexError:
            continue
        ad_data = {
            "username": raw_user_data[0],
            "user_id": userId,
            "profile_picture": 'http://localhost:' + request.environ.get(
                'SERVER_PORT') + '/static/profilePictures/propic.png',
            "title": row[1],
            "ad_image": 'http://localhost:' + request.environ.get(
                'SERVER_PORT') + '/'.join(['/static', 'images', str(row[0]), 'image0.jpg']),
            "rate": row[2],
            "duration": row[3],
            "ad_id": row[0],
            "status": -1
        }
        data.append(ad_data)

    return jsonify(data), 200


@app.route('/api/hide', methods=['POST'])
@login_required
def hide_ad():
    json_ = request.get_json()
    advertise_id = json_.get('advertise_id')
    code = json_.get('code')
    if code not in (0, 1):
        return failure("Invalid status", 400)
    if not can_edit_ad(advertise_id):
        return failure("Advertisement not available", 404)
    db.run_query("UPDATE advertisement SET status = ? WHERE advertiseId = ?", (code, advertise_id))
    return jsonify({
        "success": True,
        "message": "Advertise set status Success"
    }), 200


@app.route('/api/delete/ad/<int:ad_id>', methods=['DELETE'])
@login_required
def delete_ad(ad_id):
    if not can_edit_ad(ad_id):
        return failure("Advertisement not available", 404)
    sql = "SELECT 1 FROM reservation WHERE advertiseId = ? AND isCancelled = 0 AND returnDate >= ?"
    if db.get_data(sql, (ad_id, date.today().isoformat())):
        return failure("Cancel the active bookings first", 409)
    try:
        db.execute('BEGIN')
        db.execute("DELETE FROM reservation WHERE advertiseId = ?", (ad_id,))
        # the advertisement is removed with its vehicle (ON DELETE CASCADE)
        db.execute("""
        DELETE FROM vehicle
        WHERE vehicleId in (
        SELECT vehicleId FROM advertisement WHERE advertiseId = ?
        )
        """, (ad_id,))
        db.commit()
    except Exception:
        db.rollback()
        logger.exception('Advertisement delete failed')
        return failure("Delete Unsuccessful", 500)
    return jsonify({
        "success": True,
        "message": "Advertise Delete Success"
    }), 200


@app.route('/api/book', methods=['POST'])
@login_required
def book_ad():
    data = request.get_json()
    ad_id = data.get('adId')
    try:
        pickup = date.fromisoformat(data.get('pickupDate'))
        return_ = date.fromisoformat(data.get('returnDate'))
    except (TypeError, ValueError):
        return failure("Select pickup and return dates", 400)
    if pickup < date.today():
        return failure("Pickup date is in the past", 400)
    if return_ < pickup:
        return failure("Return date is before the pickup date", 400)
    ad = db.get_data("SELECT userId FROM advertisement WHERE advertiseId = ? AND status = 1", (ad_id,))
    if not ad:
        return failure("Advertisement not available", 404)
    if ad[0][0] == g.user['userId']:
        return failure("You cannot book your own vehicle", 400)
    # check and insert in one statement so two people cannot take the same dates
    sql = """
    INSERT INTO reservation(pickupDate, returnDate, advertiseId, userId)
    SELECT ?, ?, ?, ? WHERE NOT EXISTS(
    SELECT 1 FROM reservation
    WHERE advertiseId = ? AND isCancelled = 0 AND pickupDate <= ? AND returnDate >= ?
    )
    """
    pickup, return_ = pickup.isoformat(), return_.isoformat()
    booked = db.execute(sql, (pickup, return_, ad_id, g.user['userId'], ad_id, return_, pickup)).rowcount
    db.commit()
    if not booked:
        return failure("Already booked for those dates", 409)
    return jsonify({"success": True, "message": "Booking Success"}), 200


@app.route('/api/get/bookings')
@login_required
def get_bookings():
    user_id = g.user['userId']
    sql = """
    SELECT r.reservationId, a.advertiseId, a.title, r.pickupDate, r.returnDate, r.isCancelled,
    b.username, b.mobile, a.userId = ?, r.isCancelled = 0 AND r.returnDate >= ?
    FROM reservation r
    JOIN advertisement a ON a.advertiseId = r.advertiseId
    JOIN baseUser b ON b.userId = r.userId
    WHERE r.userId = ? OR a.userId = ?
    ORDER BY r.pickupDate DESC
    """
    rows = db.get_data(sql, (user_id, date.today().isoformat(), user_id, user_id))
    return jsonify([{
        "reservationId": row[0],
        "adId": row[1],
        "title": row[2],
        "pickupDate": row[3],
        "returnDate": row[4],
        "isCancelled": bool(row[5]),
        "renterName": row[6],
        "renterMobile": row[7],
        "isReceived": bool(row[8]),
        "canCancel": bool(row[9])
    } for row in rows]), 200


@app.route('/api/cancel-booking', methods=['POST'])
@login_required
def cancel_booking():
    user_id = g.user['userId']
    sql = """
    UPDATE reservation SET isCancelled = 1
    WHERE reservationId = ? AND isCancelled = 0 AND returnDate >= ?
    AND (userId = ? OR advertiseId IN (SELECT advertiseId FROM advertisement WHERE userId = ?))
    """
    reservation_id = request.get_json().get('reservationId')
    cancelled = db.execute(sql, (reservation_id, date.today().isoformat(), user_id, user_id)).rowcount
    db.commit()
    if not cancelled:
        return failure("Booking not available", 404)
    return jsonify({"success": True, "message": "Booking Cancelled"}), 200


@app.route('/api/admin/ads')
@admin_required
def get_all_ads():
    sql = """
    SELECT a.advertiseId, a.title, a.rate, a.rateDuration, a.status, b.username
    FROM advertisement a JOIN baseUser b ON b.userId = a.userId
    ORDER BY a.createdAt DESC
    """
    return jsonify([{
        "adId": row[0], "title": row[1], "rate": row[2], "duration": row[3], "status": row[4], "username": row[5]
    } for row in db.get_data(sql)]), 200


@app.route('/api/admin/users')
@admin_required
def get_all_users():
    sql = """
    SELECT b.userId, b.username, b.email, b.mobile, u.isUser
    FROM baseUser b JOIN user u ON u.userId = b.userId ORDER BY b.userId
    """
    return jsonify([{
        "userId": row[0], "username": row[1], "email": row[2], "mobile": row[3], "isActive": bool(row[4])
    } for row in db.get_data(sql)]), 200


@app.route('/api/admin/user-status', methods=['POST'])
@admin_required
def set_user_status():
    data = request.get_json()
    if data.get('userId') == g.user['userId']:
        return failure("You cannot disable your own account", 400)
    db.run_query("UPDATE user SET isUser = ? WHERE userId = ?", (bool(data.get('isActive')), data.get('userId')))
    return jsonify({"success": True, "message": "User status updated"}), 200


@app.cli.command('make-admin')
@click.argument('email')
def make_admin(email):
    """Give an existing account access to the admin page."""
    rows = db.get_data("SELECT userId FROM baseUser WHERE email = ?", (email,))
    if not rows:
        raise click.ClickException('No account with that email')
    db.run_query("INSERT OR REPLACE INTO administrator(userId, isAdmin) VALUES(?, 1)", rows[0])
    click.echo('Done')


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def render_angular(path):
    if path == '':
        return send_from_directory('static/green-rent', 'index.html')
    elif path.endswith('.html') or path.endswith('.css') or path.endswith('.js') or path.endswith('.png'):
        return send_from_directory('static/green-rent', path)
    else:
        return send_from_directory('static/green-rent', 'index.html')


if __name__ == '__main__':
    app.run()
    pass
