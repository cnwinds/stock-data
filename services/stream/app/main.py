from services.stream.app.runner import StreamRunner


def main() -> None:
    runner = StreamRunner()
    runner.run()


if __name__ == "__main__":
    main()
