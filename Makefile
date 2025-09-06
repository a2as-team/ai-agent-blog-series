.PHONY: run-dev run run-sub-agents-dev

run-dev:
	poetry run adk web ./src/ --reload_agents

run:
	poetry run adk web ./src/

run-sub-agents-dev:
	poetry run adk web ./src/agents --reload_agents