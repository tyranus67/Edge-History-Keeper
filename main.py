import tkinter as tk

from gui.main_window import MainWindow


def main():

    root = tk.Tk()

    app = MainWindow(root)

    root.protocol(
        "WM_DELETE_WINDOW",
        lambda: (
            app.stop(),
            root.destroy()
        )
    )

    root.mainloop()


if __name__ == "__main__":
    main()
