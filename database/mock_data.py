from database.connection import Database
from flask_bcrypt import Bcrypt

USER = [{"role": 'user', "username": "demo", "mobile": "700000000", "address": "Colombo",
         "email": "demo@example.com", "password": "$2b$10$GUSubuSGlWRvFY2BK6/4TuZamMQ8stqAbYCM.2ZpY16A5xSrxsDgq"}]

ADS = [{}]


class MockData(Database):
    def __mock_user(self):
        for user in USER:
            username = user['username']
            mobile = user['mobile']
            address = user['address']
            email = user['email']
            hashed_password = user['password']
            role = user['role']

        sql = f"""
            INSERT INTO baseUser(username, mobile, address, email, password)
            VALUES("{username}","{mobile}", "{address}","{email}","{hashed_password}")
            """
        self.run_query(sql)
        last_row_id = self.get_last_row_id()
        sql = """
            INSERT INTO {}(userId) VALUES({})
            """
        if (role == 'user'):
            sql = sql.format('user', last_row_id)
            self.run_query(sql)

    def __mock_advertisement(self):
        pass

    def mock_run(self):
        self.__mock_user()
