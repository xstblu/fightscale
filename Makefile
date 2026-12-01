.PHONY: demo scaling install
install:
	pip install -r requirements.txt
demo:        ## run self-play + aggregate + stats figure (results/stats.png)
	python3 scripts/run_demo.py
scaling:     ## run strong+weak scaling study (results/scaling.png)
	python3 scripts/run_scaling.py
