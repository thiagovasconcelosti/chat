import bcrypt

senha = '123456'
hash_senha = bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt())
print(hash_senha.decode('utf-8'))
