"""Windows entry point for the h4gen desktop application."""

import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()     # maps are made in a second process
    from h4gen.gui import main
    main()
