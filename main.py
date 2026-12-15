"""AgentWeather application entry point."""

from src.ingestion.run_ingestion import run_ingestion


def main() -> None:
    dataframe = run_ingestion()
    print("\nAgentWeather ingestion preview:")
    print(dataframe.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
