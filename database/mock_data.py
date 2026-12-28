from database.connection import Database
from database.mock_advertisement.mock_car import CAR
from database.mock_advertisement.mock_bike import BIKE
from database.mock_advertisement.mock_lorry import LORRY
import os

# nobody knows this password: sign up for an account you can log in with
USER = [{"role": 'user', "username": "demo", "mobile": "700000000", "address": "Colombo",
         "email": "demo@example.com", "password": "$2b$10$GUSubuSGlWRvFY2BK6/4TuZamMQ8stqAbYCM.2ZpY16A5xSrxsDgq"}]


class MockData(Database):
    def __init__(self):
        super().__init__()
        self.userId = 1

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

    def __mock_car_advertisement(self):
        data = CAR
        vehicle_sql = """
                INSERT INTO vehicle(type,transmissionMethod,withDriver,withAc,noOfPassengers,brandId) VALUES(
                '{}','{}','{}','{}','{}','{}'
                )
                """
        advertisement_sql = """
            INSERT INTO advertisement(title,rate,rateDuration,description,userId,vehicleId,mainImage,phone,districtId) VALUES(
            '{}','{}','{}','{}','{}','{}','image0.jpg','{}','{}')    
            """
        insurance_sql = """
            INSERT INTO insurance(insuranceType,collisonCoverage,bodyCoverage,medicalCoverage,vehicleId) VALUES(
            '{}','{}','{}','{}','{}'
            )
            """

        for item in data:
            vehicle = item['vehicle']
            advertisement = item['advertisement']
            insurance = item['insurance']
            try:
                self.execute('BEGIN')
                vehicle_query = vehicle_sql.format(vehicle['type'], vehicle['transmissionMethod'],
                                                   vehicle['withDriver'],
                                                   vehicle['withAc'], vehicle['noOfPassengers'], vehicle['brandId'])
                self.execute(vehicle_query)
                vehicleId = self.get_last_row_id()
                advertisement_query = advertisement_sql.format(advertisement['title'], advertisement['rate'],
                                                               advertisement['rateDuration'],
                                                               advertisement['description'],
                                                               self.userId, vehicleId,
                                                               advertisement['phone'], advertisement['districtId'])
                self.execute(advertisement_query)
                advertisementId = self.get_last_row_id()
                insurance_query = insurance_sql.format(insurance['insuranceType'], insurance['collisonCoverage'],
                                                       insurance['bodyCoverage'], insurance['medicalCoverage'],
                                                       vehicleId)
                self.execute(insurance_query)
                self.commit()
            except:
                self.rollback()

    def __mock_bike_advertisement(self):
        data = BIKE
        vehicle_sql = """
                        INSERT INTO vehicle(type,transmissionMethod,engineCapacity,brandId) VALUES(
                        '{}','{}','{}','{}'
                        )
                        """
        advertisement_sql = """
                    INSERT INTO advertisement(title,rate,rateDuration,description,userId,vehicleId,mainImage,phone,districtId) VALUES(
                    '{}','{}','{}','{}','{}','{}','image0.jpg','{}','{}')    
                    """
        insurance_sql = """
                    INSERT INTO insurance(insuranceType,collisonCoverage,bodyCoverage,medicalCoverage,vehicleId) VALUES(
                    '{}','{}','{}','{}','{}'
                    )
                    """
        for item in data:
            vehicle = item['vehicle']
            advertisement = item['advertisement']
            insurance = item['insurance']
            try:
                self.execute('BEGIN')
                vehicle_query = vehicle_sql.format(vehicle['type'], vehicle['transmissionMethod'],
                                                   vehicle['engineCapacity'], vehicle['brandId'])
                self.execute(vehicle_query)
                vehicleId = self.get_last_row_id()
                advertisement_query = advertisement_sql.format(advertisement['title'], advertisement['rate'],
                                                               advertisement['rateDuration'],
                                                               advertisement['description'],
                                                               self.userId, vehicleId,
                                                               advertisement['phone'], advertisement['districtId'])
                self.execute(advertisement_query)
                advertisementId = self.get_last_row_id()
                insurance_query = insurance_sql.format(insurance['insuranceType'], insurance['collisonCoverage'],
                                                       insurance['bodyCoverage'], insurance['medicalCoverage'],
                                                       vehicleId)
                self.execute(insurance_query)
                self.commit()
            except:
                self.rollback()

    def __mock_lorry_advertisement(self):
        data = LORRY
        vehicle_sql = """
                                INSERT INTO vehicle(type,transmissionMethod,engineCapacity,brandId) VALUES(
                                '{}','{}','{}','{}'
                                )
                                """
        advertisement_sql = """
                            INSERT INTO advertisement(title,rate,rateDuration,description,userId,vehicleId,mainImage,phone,districtId) VALUES(
                            '{}','{}','{}','{}','{}','{}','image0.jpg','{}','{}')    
                            """
        insurance_sql = """
                            INSERT INTO insurance(insuranceType,collisonCoverage,bodyCoverage,medicalCoverage,vehicleId) VALUES(
                            '{}','{}','{}','{}','{}'
                            )
                            """
        for item in data:
            vehicle = item['vehicle']
            advertisement = item['advertisement']
            insurance = item['insurance']
            try:
                self.execute('BEGIN')
                vehicle_query = vehicle_sql.format(vehicle['type'], vehicle['transmissionMethod'],
                                                   vehicle['engineCapacity'], vehicle['brandId'])
                self.execute(vehicle_query)
                vehicleId = self.get_last_row_id()
                advertisement_query = advertisement_sql.format(advertisement['title'], advertisement['rate'],
                                                               advertisement['rateDuration'],
                                                               advertisement['description'],
                                                               self.userId, vehicleId,
                                                               advertisement['phone'], advertisement['districtId'])
                self.execute(advertisement_query)
                advertisementId = self.get_last_row_id()
                insurance_query = insurance_sql.format(insurance['insuranceType'], insurance['collisonCoverage'],
                                                       insurance['bodyCoverage'], insurance['medicalCoverage'],
                                                       vehicleId)
                self.execute(insurance_query)
                self.commit()
            except:
                self.rollback()

    def mock_run(self):
        # seed once, otherwise deleted demo ads come back on every restart
        if self.get_data("SELECT 1 FROM baseUser LIMIT 1"):
            return
        self.__mock_user()
        self.__mock_car_advertisement()
        self.__mock_bike_advertisement()
        self.__mock_lorry_advertisement()
