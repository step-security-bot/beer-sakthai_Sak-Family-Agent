import json
from datasets import load_dataset
from trl import SFTConfig, SFTTrainer

dataset = load_dataset("Nanthasit/sakthai-combined-v12", split="train")

def formatting_func(example):
    msg = example["messages"]
    if isinstance(msg, str):
        try:
            msg = json.loads(msg)
        except:
            msg = []
    text = ""
    for m in msg:
        role = m.get("role", "")
        content = m.get("content", "") or ""
        text += f"<|im_start|>{role}\n{content}<|im_end|>\n"
    return text

trainer = SFTTrainer(
    model="Nanthasit/sakthai-context-0.5b-merged-v3",
    args=SFTConfig(
        output_dir="sakthai-0.5b-sft-v12",
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        learning_rate=2e-5,
        logging_steps=10,
        save_strategy="epoch",
        max_length=512,
        packing=False,
        use_cpu=True,
        max_steps=5,
    ),
    train_dataset=dataset,
    formatting_func=formatting_func,
)
trainer.train()
trainer.model.push_to_hub("Nanthasit/sakthai-context-0.5b-merged-v4")
