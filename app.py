import streamlit as st
import requests
import pandas as pd
import time

# --- APP CONFIGURATION ---
st.set_page_config(page_title="Domain Valuator Pro", page_icon="💰", layout="wide")

# Custom CSS for a cleaner look
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stMetric { background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    </style>
    """, unsafe_allow_html=True)

st.title("💰 Domain Portfolio Strategist")
st.markdown("Instantly value your domains using GoDaddy's **GoValue** real-time appraisal engine.")

# --- SIDEBAR: SETTINGS ---
with st.sidebar:
    st.header("🔑 API Configuration")
    api_key = st.text_input("GoDaddy API Key", type="password", help="Get this from developer.godaddy.com")
    api_secret = st.text_input("GoDaddy API Secret", type="password")
    env = st.selectbox("Environment", ["Production", "Test (OTE)"])
    
    st.divider()
    st.info("💡 **Tip:** GoDaddy appraisal limits vary by account. If you get errors, you may be hitting rate limits.")
    
    base_url = "https://api.godaddy.com/v1/domains/govalues" if env == "Production" else "https://api.ote-godaddy.com/v1/domains/govalues"

# --- MAIN INTERFACE ---
col1, col2 = st.columns([1, 2], gap="large")

with col1:
    st.subheader("📋 Input Domains")
    domains_input = st.text_area("Enter your domains (one per line)", height=300, placeholder="example.com\npremium-name.ai\ncrypto-vault.io")
    run_button = st.button("🚀 Analyze Portfolio", use_container_width=True, type="primary")

def get_valuation(domain, key, secret, url):
    headers = {"Authorization": f"sso-key {key}:{secret}", "Accept": "application/json"}
    try:
        response = requests.get(url, headers=headers, params={"domainName": domain}, timeout=10)
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 429:
            return "RATE_LIMIT"
        return None
    except Exception:
        return None

# --- EXECUTION LOGIC ---
if run_button:
    if not api_key or not api_secret:
        st.error("Please enter your API Key and Secret in the sidebar.")
    elif not domains_input.strip():
        st.warning("Please enter at least one domain to check.")
    else:
        domain_list = [d.strip() for d in domains_input.split('\n') if d.strip()]
        results = []
        
        progress_text = "Appraising domains..."
        my_bar = st.progress(0, text=progress_text)

        for i, domain in enumerate(domain_list):
            data = get_valuation(domain, api_key, api_secret, base_url)
            
            if data == "RATE_LIMIT":
                st.error("Rate limit reached. Pausing for 2 seconds...")
                time.sleep(2)
                data = get_valuation(domain, api_key, api_secret, base_url)

            if isinstance(data, dict):
                val = data.get("goValue", 0)
                prob = data.get("salesProbability", 0)
                results.append({
                    "Domain": domain,
                    "Estimated Value ($)": val,
                    "Sell Probability": f"{prob*100:.1f}%",
                    "Status": "🔥 SELL NOW" if prob > 0.5 else "💎 HODL",
                    "RawProb": prob
                })
            else:
                results.append({"Domain": domain, "Estimated Value ($)": 0, "Sell Probability": "N/A", "Status": "❌ Error", "RawProb": 0})
            
            my_bar.progress((i + 1) / len(domain_list), text=f"Processing {domain}...")

        df = pd.DataFrame(results)

        with col2:
            st.subheader("📊 Results & Insights")
            
            # Key Metrics
            total_value = df["Estimated Value ($)"].sum()
            avg_value = df["Estimated Value ($)"].mean()
            
            m1, m2 = st.columns(2)
            m1.metric("Total Portfolio Value", f"${total_value:,.0f}")
            m2.metric("Average Domain Value", f"${avg_value:,.0f}")

            # Data Display
            st.dataframe(df.drop(columns=['RawProb']), use_container_width=True, hide_index=True)

            # Export Section
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Valuation Report (CSV)",
                data=csv,
                file_name="domain_valuation_report.csv",
                mime="text/csv",
                use_container_width=True
            )
            
            # Quick Chart
            if total_value > 0:
                st.divider()
                st.subheader("Value Distribution")
                st.bar_chart(data=df, x="Domain", y="Estimated Value ($)")
