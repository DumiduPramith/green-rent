"""Run with: python -m unittest test_app"""
import io
import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from zipfile import ZipFile

from PIL import Image

import settings

tmp = tempfile.mkdtemp()
settings.DATABASE_NAME = os.path.join(tmp, 'test')  # never touch the real database

from app import app, db

app.config['AD_IMAGES'] = os.path.join(tmp, 'images')


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.owner = cls.sign_up("owner")
        cls.renter = cls.sign_up("renter")
        cls.other = cls.sign_up("other")

    @classmethod
    def sign_up(cls, name):
        cls.client.post('/api/register', json={
            "role": "user", "username": name, "mobile": "0712345678", "address": "Colombo",
            "email": name + "@test.lk", "password": "pw-" + name})
        return cls.log_in(name)

    @classmethod
    def log_in(cls, name):
        body = cls.client.post('/api/login', json={
            "role": "user", "email": name + "@test.lk", "password": "pw-" + name}).get_json()
        return {"id": body["user"]["userId"], "headers": {"Authorization": "Bearer " + body["token"]}}

    def post_ad(self, title, image_name='image0.jpg', vehicle_type='bike'):
        picture, archive = io.BytesIO(), io.BytesIO()
        Image.new('RGB', (10, 10)).save(picture, 'JPEG')
        with ZipFile(archive, 'w') as z:
            z.writestr(image_name, picture.getvalue())
        archive.seek(0)
        part = lambda value: (io.BytesIO(json.dumps(value).encode()), 'x.json')
        return self.client.post('/api/post-ad', headers=self.owner["headers"], data={
            "files": (archive, 'file.zip'),
            "vehicle": part({"type": vehicle_type, "transmission": "auto", "brand": 1}),
            "insurance": part({"insuranceType": "full", "collisonCoverage": True, "bodyCoverage": True,
                               "medicalCoverage": True}),
            "details": part({"title": title, "rate": 100, "duration": "daily", "description": "It's nice",
                             "phone": 712345678, "district": 1, "enginecapacity": 150, "userId": 1}),
        }).get_json()

    def new_ad(self, title):
        self.assertTrue(self.post_ad(title)["success"])
        return db.get_data("SELECT advertiseId FROM advertisement WHERE title = ?", (title,))[0][0]

    def book(self, user, ad_id, start, end):
        return self.client.post('/api/book', headers=user["headers"], json={
            "adId": ad_id, "pickupDate": day(start), "returnDate": day(end)}).status_code

    def test_login_rejects_bad_credentials_and_injection(self):
        for email in ("nobody@test.lk", "' UNION SELECT 'x', 1, 'x', 1 --"):
            res = self.client.post('/api/login', json={"role": "user", "email": email, "password": "x"})
            self.assertEqual(res.status_code, 401)

    def test_register_rejects_other_roles_and_duplicates(self):
        body = {"role": "administrator", "username": "x", "mobile": "1", "address": "x", "email": "x@test.lk",
                "password": "x"}
        self.assertEqual(self.client.post('/api/register', json=body).status_code, 400)
        body.update(role="user", email="owner@test.lk")
        self.assertEqual(self.client.post('/api/register', json=body).status_code, 409)

    def test_post_ad_belongs_to_logged_in_user(self):
        ad_id = self.new_ad("Owner's bike")
        details = self.client.get(f'/api/get/ad-details/{ad_id}').get_json()
        self.assertEqual(details["userId"], self.owner["id"])
        self.assertEqual(details["description"], "It's nice")
        self.assertEqual(len(details["images"]), 1)
        self.assertEqual(self.client.post('/api/post-ad').status_code, 401)

    def test_post_ad_keeps_images_in_folder_and_recovers_from_bad_type(self):
        self.assertFalse(self.post_ad("Bad type", vehicle_type='boat')["success"])
        self.assertTrue(self.post_ad("Escape", image_name='../../escaped.jpg')["success"])
        self.assertFalse(os.path.exists(os.path.join(tmp, 'escaped.jpg')))

    def test_only_owner_can_hide_and_delete(self):
        ad_id = self.new_ad("Ownership")
        hide = {"advertise_id": ad_id, "code": 0}
        self.assertEqual(self.client.post('/api/hide', json=hide).status_code, 401)
        self.assertEqual(self.client.post('/api/hide', json=hide, headers=self.renter["headers"]).status_code, 404)
        self.assertEqual(self.client.delete(f'/api/delete/ad/{ad_id}').status_code, 401)
        self.assertEqual(
            self.client.delete(f'/api/delete/ad/{ad_id}', headers=self.renter["headers"]).status_code, 404)
        self.assertEqual(self.client.post('/api/hide', json=hide, headers=self.owner["headers"]).status_code, 200)
        self.assertEqual(self.client.get(f'/api/get/ad-details/{ad_id}').status_code, 404)
        url = f'/api/get/ads/{self.owner["id"]}'
        seen = lambda **kw: {ad["ad_id"]: ad["status"] for ad in self.client.get(url, **kw).get_json()}
        self.new_ad("Visible")
        self.assertNotIn(ad_id, seen())
        self.assertEqual(set(seen().values()), {-1})
        self.assertEqual(seen(headers=self.owner["headers"])[ad_id], 0)

    def test_booking(self):
        ad_id = self.new_ad("Bookable")
        self.assertEqual(self.client.post('/api/book', json={}).status_code, 401)
        self.assertEqual(self.book(self.owner, ad_id, 1, 2), 400)
        self.assertEqual(self.book(self.renter, ad_id, -1, 2), 400)
        self.assertEqual(self.book(self.renter, ad_id, 3, 2), 400)
        self.assertEqual(self.book(self.renter, 99999, 1, 2), 404)
        self.assertEqual(self.book(self.renter, ad_id, 5, 8), 200)
        for start, end in ((5, 8), (8, 9), (1, 5), (6, 7), (1, 20)):
            self.assertEqual(self.book(self.other, ad_id, start, end), 409, (start, end))
        self.assertEqual(self.book(self.other, ad_id, 9, 9), 200)

        bookings = lambda user: [b for b in self.client.get(
            '/api/get/bookings', headers=user["headers"]).get_json() if b["adId"] == ad_id]
        self.assertEqual(len(bookings(self.owner)), 2)
        self.assertTrue(bookings(self.owner)[0]["isReceived"])
        mine, = bookings(self.renter)
        self.assertFalse(mine["isReceived"])

        cancel = lambda user: self.client.post('/api/cancel-booking', headers=user["headers"], json={
            "reservationId": mine["reservationId"]}).status_code
        delete = lambda: self.client.delete(f'/api/delete/ad/{ad_id}', headers=self.owner["headers"]).status_code
        self.assertEqual(cancel(self.other), 404)
        self.assertEqual(delete(), 409)
        self.assertEqual(cancel(self.renter), 200)
        self.assertEqual(cancel(self.renter), 404)
        self.assertEqual(self.book(self.other, ad_id, 5, 8), 200)
        for booking in bookings(self.owner):
            if booking["canCancel"]:
                self.client.post('/api/cancel-booking', headers=self.owner["headers"], json={
                    "reservationId": booking["reservationId"]})
        self.assertEqual(delete(), 200)
        self.assertEqual(self.client.get(f'/api/get/ad-details/{ad_id}').status_code, 404)

    def test_admin(self):
        self.sign_up("boss")
        self.assertEqual(app.test_cli_runner().invoke(args=['make-admin', 'boss@test.lk']).exit_code, 0)
        boss, victim = self.log_in("boss"), self.sign_up("victim")
        self.assertEqual(self.client.get('/api/admin/ads').status_code, 401)
        self.assertEqual(self.client.get('/api/admin/users', headers=self.renter["headers"]).status_code, 403)
        self.assertEqual(self.client.get('/api/admin/users', headers=boss["headers"]).status_code, 200)
        status = lambda user_id, active: self.client.post('/api/admin/user-status', headers=boss["headers"], json={
            "userId": user_id, "isActive": active}).status_code
        self.assertEqual(status(boss["id"], False), 400)
        self.assertEqual(status(victim["id"], False), 200)
        self.assertEqual(self.client.get('/api/get/bookings', headers=victim["headers"]).status_code, 401)
        self.assertEqual(status(victim["id"], True), 200)
        self.assertEqual(self.client.get('/api/get/bookings', headers=victim["headers"]).status_code, 200)
        ad_id = self.new_ad("Admin removes")
        self.assertEqual(self.client.delete(f'/api/delete/ad/{ad_id}', headers=boss["headers"]).status_code, 200)

    def test_search_and_demo_data(self):
        found = lambda **q: self.client.get('/api/get/search', query_string=q).get_json()
        self.assertTrue(found(search='tesla'))
        self.assertEqual(found(search="x%' OR 1=1 --"), [])
        self.assertTrue(self.client.get('/api/get/brand-names?type=car').get_json())
        count = lambda: db.get_data("SELECT COUNT(*) FROM advertisement")[0][0]
        before = count()
        db.mock_run()
        self.assertEqual(count(), before)


if __name__ == '__main__':
    unittest.main()
