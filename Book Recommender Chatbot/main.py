import pandas as pd

data=pd.read_csv('data.csv')
print(data.head())
print(data.columns)

new_data=data.drop(columns=[ "isbn10","subtitle","ratings_count"])
print(new_data.columns)
print(new_data["categories"] )
print(new_data["description"])
new_data["description"] = new_data["description"].fillna("No description available")
new_data["book_id"]=new_data["isbn13"]
new_data.drop(columns=["isbn13"], inplace=True)
print(new_data["description"].isnull().sum())
print(new_data["description"][0] )
new_data["published_year"] = new_data["published_year"].fillna(0).astype(int)
new_data["num_pages"] = new_data["num_pages"].fillna(0).astype(int)
print(new_data.head())

new_data.to_csv('cleaned_data.csv', index=False)
