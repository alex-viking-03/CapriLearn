score = 10

if score >= 5:
	print("Доступ открыт")
else:
	print("Доступ закрыт")

for i in range(8):
	if i < 4:
		move("down")
	else:
		move("right")