class Config(object):
    SECRET_KEY = "clave-secreta"
    SESSION_COOKIE = False

class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:root@127.0.0.1/examen_pizzas_melchor_ruiz'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
