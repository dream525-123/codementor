# 学生代码:查询语句用字符串拼接构造
name = input("用户名: ")
query = "SELECT * FROM users WHERE name='" + name + "'"
print("执行查询:", query)
