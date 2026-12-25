# For coding agents

- The docs are at https://docs.axioncrypto.net. Read https://docs.axioncrypto.net/llms.txt first.
- Work with a test key (`axion_test_...`) until the user says otherwise. The key comes from `AXION_API_KEY` and never goes into a file, an address or a log.
- `listen.py` is the whole program. `on_event()` is the place for the user's code.
- Try a change with `python listen.py <case>`: `message_posted`, `message_edited`, `message_deleted`, `signal_created`, `signal_updated`, `signal_closed`, `signal_cancelled`, `connection_closing`, `connection_lost`, `connection_silent`, `switched_off`, `bad_signature`.
