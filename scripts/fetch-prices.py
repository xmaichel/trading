import json
for t in ["VOO","SPY","QQQ"]:
    with open("data/prices/" + t.lower() + ".json") as f:
        d = json.load(f)["chart"]["result"][0]["meta"]
    print(d["symbol"] + "|" + str(d["regularMarketPrice"]) + "|" + str(d["chartPreviousClose"]))
