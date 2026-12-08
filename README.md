# Trading Rules A/B Test

Does giving Claude more market information help it write better trading rules? This repository has our test plan. It will also hold the locked rules, results, and decision when they're ready.

**SecondSight is our product, so we have an interest in this test.** Claude and the backtests use SecondSight's tools. The repository is under the `richard-nend` account.

**This is a backtest. It uses no real money, exchange account, or live orders, and it isn't live paper trading.** The 10,000 USD balance is simulated. This is for education only, not trading advice. A pass doesn't promise future profit.

## What we compare
- **Set A:** price and volume candles.
- **Set B:** the same candles plus funding rate and open interest, with the tools and building blocks that use them.

Any difference could come from the information, the tools, or the blocks. "We can't tell" is a possible answer. The full rules are in [TEST_RULES.md](TEST_RULES.md).

## Three releases
| Release | When | What it adds |
|---|---|---|
| `criteria-3` | Before the first run (supersedes stopped `criteria-1` and `criteria-2`; see [corrections/criteria-1-stop.md](corrections/criteria-1-stop.md) and [corrections/criteria-2-stop.md](corrections/criteria-2-stop.md)) | Test rules, prompts, tools and blocks, server instructions, the gap check for Claude's 30 days of data, the hash of the label list, and the code that converts the results and calculates the decision |
| `rules-1` | At the lock, before the new period | Every run and its final rules, if it has any, including failures, errors, violations, and reruns. It also has the checks for each run, the label list, and the lock details |
| `results-1` | After the new period | Results, gap checks, and the decision. If we stop the test, it gives the reason and no decision |

We don't change a release after publishing it. If something is wrong, we publish a separate correction. Once the new period starts, we don't change the rules or criteria.

## How to check a release
1. Download `bundle.zip` and `SHA256SUMS` from the release into an empty folder. Don't use the source code files GitHub creates automatically. Open the folder in a terminal and run:
   ```sh
   unzip bundle.zip
   shasum -a 256 -c SHA256SUMS
   ```
   On Linux, use `sha256sum -c SHA256SUMS` for the second command. Every line should say `OK`.
2. Check that the release page says "Immutable."
3. Once the proof is ready, we add the release's `.ots` file to this repository's `proofs/` folder. A release that can't be changed can't have files added to it, so the proof isn't in the release. Use the `.ots` file and `SHA256SUMS` with [OpenTimestamps](https://opentimestamps.org/) to check the Bitcoin block time. If you use the website, you have to trust it. To check it yourself, the OpenTimestamps guide says you need a Bitcoin node.
4. To recalculate the decision after `results-1`, follow [judge/README.md](judge/README.md).

## What the proof can't show
- An immutable release helps show that its files haven't changed. We don't use it as proof of the exact time. The title and description can still be edited.
- OpenTimestamps shows that the file existed before a Bitcoin block. It doesn't show who made it or whether everything in it is true.
- Neither one shows that every run is here, or that we didn't make other versions or do other runs before publishing. The numbered labels and the hash we publish first can help you spot missing or changed labels, but they can't prove that nothing else was run.
- The proof for `results-1` only shows that the results existed by then. The earlier releases are the ones that show what we set before the new period.
- We don't use commit dates as proof because they can be changed.

## What we don't publish
- Keys, tokens, account details, request and response IDs, server connection details, local folder paths, and raw request logs.
- Raw market data, or values that could be used to closely rebuild it. We leave out fill sizes because, with the daily account values, they could sometimes show almost exactly how much the price changed in a day. This means you can't check whether each action matches its size. We also leave out fill prices unless we confirm that we can share them. If Claude's answer includes raw data, we remove that part.
- Private product code and internal notes.

When we remove part of a file, we say what we removed and why. If that means you can't recalculate something, we say so.

## License
The text we wrote in `README.md`, `TEST_RULES.md`, `tools-and-blocks.md`, `judge/README.md`, and `prompts/` is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). You can use and adapt it if you give credit.

This license doesn't cover the code in `judge/`, `server-instructions.txt`, Claude's answers, run records, results, market data, or anyone else's content. **We haven't given permission to reuse anything that isn't listed above.** If we choose terms for other files, we'll list them by file.
