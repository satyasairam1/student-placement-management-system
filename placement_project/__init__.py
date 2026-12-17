"""
Configure PyMySQL as the MySQLdb adapter so Django connects seamlessly to MySQL
on Windows, macOS, and Linux without requiring native C build tools.
"""
import pymysql

pymysql.install_as_MySQLdb()
