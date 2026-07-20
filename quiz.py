score = 0

print("--- PYTHON QUIZ GAME ---")

ans1 = input("Q1. Python me print karne ke liye kya likhte hain? ")
if ans1 == "print":
    print("Sahi jawab! +1 Point")
    score = score + 1
else:
    print("Galat jawab!")

ans2 = input("Q2. 5 + 5 ka answer kya hoga? ")
if ans2 == "10":
    print("Sahi jawab! +1 Point")
    score = score + 1
else:
    print("Galat jawab!")

print("Aapka Total Score hai:", score)


