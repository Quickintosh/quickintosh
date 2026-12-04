# Incremental speech freshness

The latest stored user request was a natural request to count desktop items. It is handled by the existing local count route. The caption reducer retained message text/ID across patches but discarded the initial creation timestamp; later fragments therefore lost eligibility as live input. The reducer now preserves that timestamp across incremental patches, and freshness checks use the accumulated message metadata. Old history and assistant text remain ineligible.

59 JavaScript tests passed. The native popup/WebRTC fixture sent a fresh initial “Consegue” message followed by a patch containing “ contar quantos itens tem na minha área de trabalho agora”. It reached the real local observation API and counted the known fixture files without a harness start. This verifies the supported event shape; it is not a claim that every possible website protocol variant or cloud task is validated.
