import pymysql

# Habilita PyMySQL como driver compatible con mysqlclient para conexiones MySQL
pymysql.version_info = (2, 2, 7, "final", 0)
pymysql.install_as_MySQLdb()
