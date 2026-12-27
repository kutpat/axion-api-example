# Axion API example

A small Python program that stays connected to the [Axion API](https://docs.axioncrypto.net) and gets every new message and signal the moment it is out. Copy it and put your own code into `on_event()`.

You need Python 3.10 or newer and a key from [axioncrypto.net/account/api](https://axioncrypto.net/account/api). A test key is free and works with made-up data.

```
pip install -r requirements.txt
```

Put your key into the environment variable `AXION_API_KEY`, then

```
python listen.py
```

What it does for you:

- remembers the last event in `last_event.txt`, so after a restart you get what you missed
- connects again by itself, and waits as long as the API asks it to
- says when messages or signals are switched off for a while
- checks the signature of every message and signal

It places no trades and has no opinion on what you do with a signal.

Use and change it as you like.

With a test key you can play single cases, for example `python listen.py signal_closed` or `python listen.py bad_signature`. The docs have the full list.
