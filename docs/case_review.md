# Source-level case review

These purposively selected pilot cases illustrate distinct failure modes. The analysis is an AI-assisted inspection of the saved outputs. It is not a human annotation study. Case numbers refer to first occurrence of each distinct ID in the pilot `raw.jsonl`. Chunk IDs are local to a question.

## Case 3 · A lexical false positive

**ID** `5adf58f15542993a75d264d2`

The question seeks a television series featuring an actor from *The Young Ones*. Both retrieval systems repeated *The Young Ones*. The graph response cited C1 and C7. C1 names Ade Edmondson and *The Comic Strip Presents...*, the target answer. C7 discusses another show with overlapping cast. The graph explanation mentions that other show, while the answer repeats the series from the question. All needed words occur in the cited text. The lexical check passed even though the answer misses the intended relation. A better check would test that the answer is the object of the requested relation.

## Case 6 · A lexical false negative

**ID** `5a89fb525542993b751ca9d6`

The question asks for the composer of *Night Ferry*. Both retrieval modes returned Anna Clyne. The graph citation C6 explicitly identifies the composer and the location and date of the performance. The model paraphrased the passage. The verifier assigned partial support. Vector RAG supplied no source IDs for its answer. This separates correctness, the presence of a citation, and successful lexical matching.

## Case 8 · A bridge entity was lost

**ID** `5a80aeff5542996402f6a5eb`

The graph retriever supplied every annotated supporting sentence. Qwen cited only C1, the passage about Ivory Lee Brown and his nephew Adrian Peterson. The answer “first freshman” omits the runner-up qualification. The explanation attributes the achievement to Brown. A stronger evaluation would require citations for both the relationship and the achievement, and distinguish the two people.

## Case 12 · The one pilot exact-match difference

**ID** `5ae224da554299234fd043ee`

The question asks whether both Gibson and Zurracapote contain gin. Vector RAG answered no, matching the label. GraphRAG-SLM answered yes and cited only C7, which covers Gibson. The explanation establishes that both drinks contain alcohol, a weaker fact that cannot support the gin claim. Both modes supplied all annotated facts and the same three chunk IDs in different order. The single-question gap therefore involves evidence use, with ordering and additional graph text as possible contributors. This run does not distinguish their effects.

## What to test next

Compare a fixed set of ranked chunks with and without the paths, hold passage order constant, and require a separate supporting citation per constituent claim. Test revised prompts on development data and reserve unseen questions for final confirmation. Human reviewers can start from the blinded worksheets in each experiment folder.
