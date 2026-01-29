from itsdangerous import URLSafeTimedSerializer
secret_key='bhavya@2'
salt='Otpverify'
def endata(data):
    serializer=URLSafeTimedSerializer(secret_key)
    return serializer.dumps(data,salt=salt)

def dndata(data):
    serializer=URLSafeTimedSerializer(secret_key)
    return serializer.loads(data,salt=salt,max_age=30)