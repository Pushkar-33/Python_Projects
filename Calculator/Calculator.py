from tkinter import *

root = Tk()
root.title("Calculator")

#Frames
e_frame = Frame(root, bg="lightblue", bd=10, relief="ridge")
e_frame.pack()


b_frame = Frame(root, bg="lightgray", bd=10, relief="ridge")
b_frame.pack()


e = Entry(e_frame, width=52, borderwidth=5)
e.grid(row=0, column=0)

def button_click(number):
    curr = e.get()
    e.delete(0, END)
    e.insert(0, str(curr) + str(number))

def clear():
    e.delete(0, END)

def equal():
    second_num = e.get()
    e.delete(0, END)

    if math == "addition":
        e.insert(0, f_num + int(second_num))

    if math == "subtraction":
        e.insert(0, f_num - int(second_num))

    if math == "multipication":
        e.insert(0, f_num * int(second_num))

    if math == "division":
        e.insert(0, f_num / int(second_num))

def add():
    first_num = e.get()
    global f_num
    global math
    math = "addition"
    f_num = int(first_num)
    e.delete(0, END)

def subtract():
    first_num = e.get()
    global f_num
    global math
    math = "subtraction"
    f_num = int(first_num)
    e.delete(0, END)

def multiply():
    first_num = e.get()
    global f_num
    global math
    math = "multipication"
    f_num = int(first_num)
    e.delete(0, END)

def divide():
    first_num = e.get()
    global f_num
    global math
    math = "division"
    f_num = int(first_num)
    e.delete(0, END)



#Define Buttons
Button_1 = Button(b_frame, text="1", padx=32, pady=12, command=lambda: button_click(1))
Button_2 = Button(b_frame, text="2", padx=32, pady=12, command=lambda: button_click(2))
Button_3 = Button(b_frame, text="3", padx=32, pady=12, command=lambda: button_click(3))
Button_4 = Button(b_frame, text="4", padx=32, pady=12, command=lambda: button_click(4))
Button_5 = Button(b_frame, text="5", padx=32, pady=12, command=lambda: button_click(5))
Button_6 = Button(b_frame, text="6", padx=32, pady=12, command=lambda: button_click(6))
Button_7 = Button(b_frame, text="7", padx=32, pady=12, command=lambda: button_click(7))
Button_8 = Button(b_frame, text="8", padx=32, pady=12, command=lambda: button_click(8))
Button_9 = Button(b_frame, text="9", padx=32, pady=12, command=lambda: button_click(9))
Button_0 = Button(b_frame, text="0", padx=32, pady=12, command=lambda: button_click(0))

Button_add = Button(b_frame, text="+", padx=32, pady=12, command=add)
Button_subtract = Button(b_frame, text="-", padx=34, pady=12, command=subtract)
BUtton_mult = Button(b_frame, text="x", padx=32, pady=12, command=multiply)
Button_div = Button(b_frame, text="/", padx=32, pady=12, command=divide)

Button_equal = Button(b_frame, text="=", padx=32, pady=12, command=equal)
Button_clear = Button(b_frame, text="C", padx=32, pady=12, command=clear)

#put buttons on screen
Button_1.grid(row=3, column=0)
Button_2.grid(row=3, column=1)
Button_3.grid(row=3, column=2)
Button_subtract.grid(row=3, column=3)

Button_4.grid(row=2, column=0)
Button_5.grid(row=2, column=1)
Button_6.grid(row=2, column=2)
Button_add.grid(row=2, column=3)

Button_7.grid(row=1, column=0)
Button_8.grid(row=1, column=1)
Button_9.grid(row=1, column=2)
Button_clear.grid(row=1, column=3)

Button_0.grid(row=4, column=0)
BUtton_mult.grid(row=4, column=2)
Button_div.grid(row=4, column=1)
Button_equal.grid(row=4, column=3)

root.mainloop()