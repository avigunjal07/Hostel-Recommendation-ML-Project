import pandas as pd
from difflib import get_close_matches

class HostelRecommender:
    def __init__(self, data_path):
        self.df = pd.read_csv(data_path)
        self.df.dropna(subset=['Near College', 'Hostel Name'], inplace=True)

    def recommend_by_college(self, college_name, top_n=5):
        matched_college = get_close_matches(college_name, self.df['Near College'].unique(), n=1, cutoff=0.6)
        if not matched_college:
            return []

        filtered_df = self.df[self.df['Near College'] == matched_college[0]]
        return filtered_df.head(top_n).to_dict(orient='records')

    def get_hostel_by_name(self, hostel_name):
        try:
            return self.df[self.df['Hostel Name'] == hostel_name].iloc[0].to_dict()
        except IndexError:
            return None
        # Load dataset
        df = pd.read_csv('final_combined_hostel_recommendations.csv')

        # Fill missing values only in object (string) columns
        df[df.select_dtypes(include='object').columns] = df.select_dtypes(include='object').fillna("Not Available")
