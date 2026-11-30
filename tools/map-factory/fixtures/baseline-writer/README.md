These two constructor files are exact snapshots from 912def460f45da5356d8a66f5c74f236b3144eab. Historical native fixture checks use this writer; they do not qualify the stock-style water trial.

`crp.py` is the unchanged pre-at-rest packer from PR111 base792d8967538e7c7b6da56e0d00a684866d90d4df (SHA2275bf3670f8f15ac9031e07b708121344507f6ddfa5cf1536c4d9c5c1c0a8f8). Historical fixture bindings read this exact writer; a separate current-source hash binds the revised packer with its at-rest gate. This does not transfer old native qualification to new water.
