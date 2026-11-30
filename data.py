import pandas as pd

# Different languages of problems contained
splits = {
    'c': 'data/c-00000-of-00001.parquet', 
    'cpp': 'data/cpp-00000-of-00001.parquet', 
    'js': 'data/js-00000-of-00001.parquet', 
    'rust': 'data/rust-00000-of-00001.parquet', 
    'java': 'data/java-00000-of-00001.parquet', 
    'cs': 'data/cs-00000-of-00001.parquet'
}

# Create datasets for tasks
df_c = pd.read_parquet("hf://datasets/SWE-bench-Live/MultiLang/" + splits["c"])
df_cpp = pd.read_parquet("hf://datasets/SWE-bench-Live/MultiLang/" + splits["cpp"])
df_js = pd.read_parquet("hf://datasets/SWE-bench-Live/MultiLang/" + splits["js"])
df_rust = pd.read_parquet("hf://datasets/SWE-bench-Live/MultiLang/" + splits["rust"])
df_java = pd.read_parquet("hf://datasets/SWE-bench-Live/MultiLang/" + splits["java"])
df_cs = pd.read_parquet("hf://datasets/SWE-bench-Live/MultiLang/" + splits["cs"])

# Limit to only the issues from after the cutoff data
datasets = [data[pd.to_datetime(data["created_at"], utc=True) >= "2026-07-01"] for data in [df_c, df_cpp, df_js, df_rust, df_java, df_cs]]

# Save datasets as CSVs
for i in range(len(datasets)):
    datasets[i].to_json("Data/" + list(splits.keys())[i] + ".jsonl", orient="records", lines=True)
