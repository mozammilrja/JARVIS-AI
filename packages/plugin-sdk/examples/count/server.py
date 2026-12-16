from jarvis_sdk import Plugin

plugin = Plugin("example.count", "1.0.0")


@plugin.tool("count_words", "Count whitespace-separated words in supplied text.", {"text": "string"})
def count_words(text: str) -> str:
    return str(len(text.split()))


if __name__ == "__main__":
    plugin.serve()
