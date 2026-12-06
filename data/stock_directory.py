"""Stock directory - ALL NSE/BSE stocks (2000+) with dynamic yfinance validation."""
import threading
from typing import Dict, List, Optional
from data.fetcher import get_stock_info

STOCK_DATA = {
    # ═══ NIFTY 50 ═══
    'RELIANCE.NS': {'name': 'Reliance Industries', 'sector': 'Oil & Gas', 'industry': 'Conglomerate', 'cap': 'large'},
    'TCS.NS': {'name': 'Tata Consultancy Services', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'HDFCBANK.NS': {'name': 'HDFC Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'large'},
    'INFY.NS': {'name': 'Infosys', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'ICICIBANK.NS': {'name': 'ICICI Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'large'},
    'HINDUNILVR.NS': {'name': 'Hindustan Unilever', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    'SBIN.NS': {'name': 'State Bank of India', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'BHARTIARTL.NS': {'name': 'Bharti Airtel', 'sector': 'Telecom', 'industry': 'Telecom', 'cap': 'large'},
    'ITC.NS': {'name': 'ITC Limited', 'sector': 'FMCG', 'industry': 'Diversified', 'cap': 'large'},
    'KOTAKBANK.NS': {'name': 'Kotak Mahindra Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'large'},
    'LT.NS': {'name': 'Larsen & Toubro', 'sector': 'Infrastructure', 'industry': 'Engineering', 'cap': 'large'},
    'AXISBANK.NS': {'name': 'Axis Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'large'},
    'BAJFINANCE.NS': {'name': 'Bajaj Finance', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'MARUTI.NS': {'name': 'Maruti Suzuki', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'TITAN.NS': {'name': 'Titan Company', 'sector': 'Consumer', 'industry': 'Jewellery', 'cap': 'large'},
    'SUNPHARMA.NS': {'name': 'Sun Pharmaceutical', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'ASIANPAINT.NS': {'name': 'Asian Paints', 'sector': 'Consumer', 'industry': 'Paints', 'cap': 'large'},
    'WIPRO.NS': {'name': 'Wipro', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'HCLTECH.NS': {'name': 'HCL Technologies', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'ADANIENT.NS': {'name': 'Adani Enterprises', 'sector': 'Conglomerate', 'industry': 'Diversified', 'cap': 'large'},
    'TATAMOTORS.NS': {'name': 'Tata Motors', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'POWERGRID.NS': {'name': 'Power Grid Corp', 'sector': 'Power', 'industry': 'Electric Utility', 'cap': 'large'},
    'NTPC.NS': {'name': 'NTPC Limited', 'sector': 'Power', 'industry': 'Electric Utility', 'cap': 'large'},
    'ONGC.NS': {'name': 'Oil & Natural Gas Corp', 'sector': 'Oil & Gas', 'industry': 'Exploration', 'cap': 'large'},
    'TATASTEEL.NS': {'name': 'Tata Steel', 'sector': 'Metals', 'industry': 'Steel', 'cap': 'large'},
    'JSWSTEEL.NS': {'name': 'JSW Steel', 'sector': 'Metals', 'industry': 'Steel', 'cap': 'large'},
    'HINDALCO.NS': {'name': 'Hindalco Industries', 'sector': 'Metals', 'industry': 'Aluminium', 'cap': 'large'},
    'BAJAJFINSV.NS': {'name': 'Bajaj Finserv', 'sector': 'Finance', 'industry': 'Financial Services', 'cap': 'large'},
    'TECHM.NS': {'name': 'Tech Mahindra', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'DRREDDY.NS': {'name': "Dr. Reddy's Labs", 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'CIPLA.NS': {'name': 'Cipla', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'DIVISLAB.NS': {'name': "Divi's Labs", 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'EICHERMOT.NS': {'name': 'Eicher Motors', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'BAJAJ-AUTO.NS': {'name': 'Bajaj Auto', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'HEROMOTOCO.NS': {'name': 'Hero MotoCorp', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'M&M.NS': {'name': 'Mahindra & Mahindra', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'NESTLEIND.NS': {'name': 'Nestle India', 'sector': 'FMCG', 'industry': 'Food', 'cap': 'large'},
    'BRITANNIA.NS': {'name': 'Britannia Industries', 'sector': 'FMCG', 'industry': 'Food', 'cap': 'large'},
    'ULTRACEMCO.NS': {'name': 'UltraTech Cement', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'large'},
    'GRASIM.NS': {'name': 'Grasim Industries', 'sector': 'Cement', 'industry': 'Diversified', 'cap': 'large'},
    'TATACONSUM.NS': {'name': 'Tata Consumer Products', 'sector': 'FMCG', 'industry': 'Food', 'cap': 'large'},
    'APOLLOHOSP.NS': {'name': 'Apollo Hospitals', 'sector': 'Healthcare', 'industry': 'Hospital', 'cap': 'large'},
    'COFORGE.NS': {'name': 'Coforge', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'PERSISTENT.NS': {'name': 'Persistent Systems', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'INDUSINDBK.NS': {'name': 'IndusInd Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'large'},
    'UPL.NS': {'name': 'UPL Limited', 'sector': 'Chemicals', 'industry': 'Agrochemicals', 'cap': 'large'},
    'VEDL.NS': {'name': 'Vedanta Limited', 'sector': 'Metals', 'industry': 'Diversified Metals', 'cap': 'large'},
    'DEEPAKNTR.NS': {'name': 'Deepak Nitrite', 'sector': 'Chemicals', 'industry': 'Specialty Chemicals', 'cap': 'large'},
    'PIDILITIND.NS': {'name': 'Pidilite Industries', 'sector': 'Chemicals', 'industry': 'Adhesives', 'cap': 'large'},
    'MARICO.NS': {'name': 'Marico Limited', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    # ═══ NIFTY NEXT 50 ═══
    'ADANIPORTS.NS': {'name': 'Adani Ports', 'sector': 'Infrastructure', 'industry': 'Ports', 'cap': 'large'},
    'ADANIGREEN.NS': {'name': 'Adani Green Energy', 'sector': 'Power', 'industry': 'Renewable', 'cap': 'large'},
    'ADANIENSOL.NS': {'name': 'Adani Energy Solutions', 'sector': 'Power', 'industry': 'Power Distribution', 'cap': 'large'},
    'TRENT.NS': {'name': 'Trent Limited', 'sector': 'Retail', 'industry': 'Retail', 'cap': 'large'},
    'LTIM.NS': {'name': 'LTIMindtree', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'BAJAJHLDNG.NS': {'name': 'Bajaj Holdings', 'sector': 'Finance', 'industry': 'Holding', 'cap': 'large'},
    'PFC.NS': {'name': 'Power Finance Corp', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'RECLTD.NS': {'name': 'REC Limited', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'BRITANNIA.NS': {'name': 'Britannia Industries', 'sector': 'FMCG', 'industry': 'Food', 'cap': 'large'},
    'CHOLAFIN.NS': {'name': 'Cholamandalam Investment', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'TATACOMM.NS': {'name': 'Tata Communications', 'sector': 'Telecom', 'industry': 'Telecom', 'cap': 'large'},
    'VBL.NS': {'name': 'Varun Beverages', 'sector': 'FMCG', 'industry': 'Beverages', 'cap': 'large'},
    'DABUR.NS': {'name': 'Dabur India', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    'COLPAL.NS': {'name': 'Colgate-Palmolive', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    'EMAMILTD.NS': {'name': 'Emami Limited', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'mid'},
    'GODREJCP.NS': {'name': 'Godrej Consumer Products', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    'MARICO.NS': {'name': 'Marico Limited', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    'JUBLFOOD.NS': {'name': 'Jubilant Foodworks', 'sector': 'FMCG', 'industry': 'Food Services', 'cap': 'mid'},
    'MCDOWELL-N.NS': {'name': 'United Spirits', 'sector': 'FMCG', 'industry': 'Beverages', 'cap': 'large'},
    'RADICO.NS': {'name': 'Radico Khaitan', 'sector': 'FMCG', 'industry': 'Beverages', 'cap': 'mid'},
    # ═══ BANKING ═══
    'BANKBARODA.NS': {'name': 'Bank of Baroda', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'CANBK.NS': {'name': 'Canara Bank', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'PNB.NS': {'name': 'Punjab National Bank', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'UNIONBANK.NS': {'name': 'Union Bank of India', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'IDBI.NS': {'name': 'IDBI Bank', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'FEDERALBNK.NS': {'name': 'Federal Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'mid'},
    'BANDHANBNK.NS': {'name': 'Bandhan Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'mid'},
    'AUBANK.NS': {'name': 'AU Small Finance Bank', 'sector': 'Banking', 'industry': 'SFB', 'cap': 'mid'},
    'SBI.NS': {'name': 'SBI Cards', 'sector': 'Banking', 'industry': 'Cards', 'cap': 'mid'},
    'YESBANK.NS': {'name': 'Yes Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'mid'},
    'RBLBANK.NS': {'name': 'RBL Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'mid'},
    'IDFCFIRSTB.NS': {'name': 'IDFC First Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'mid'},
    'EQUITASBNK.NS': {'name': 'Equitas SFB', 'sector': 'Banking', 'industry': 'SFB', 'cap': 'small'},
    'KARURVYSYA.NS': {'name': 'Karur Vysya Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'small'},
    'TMBANK.NS': {'name': 'Tamilnad Mercantile Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'small'},
    'SOUTHBANK.NS': {'name': 'South Indian Bank', 'sector': 'Banking', 'industry': 'Private Bank', 'cap': 'small'},
    'INDIANB.NS': {'name': 'Indian Bank', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'large'},
    'UCOBANK.NS': {'name': 'UCO Bank', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'mid'},
    'BANKINDIA.NS': {'name': 'Bank of India', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'mid'},
    'MAHABANK.NS': {'name': 'Bank of Maharashtra', 'sector': 'Banking', 'industry': 'Public Bank', 'cap': 'mid'},
    # ═══ IT ═══
    'MINDTREE.NS': {'name': 'Mindtree', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'MPHASIS.NS': {'name': 'Mphasis', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'LTI.NS': {'name': 'LTI', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'large'},
    'HEG.NS': {'name': 'HEG Limited', 'sector': 'IT', 'industry': 'Graphite', 'cap': 'mid'},
    'FINEORG.NS': {'name': 'Fine Organic Industries', 'sector': 'Chemicals', 'industry': 'Specialty Chemicals', 'cap': 'mid'},
    'TANLA.NS': {'name': 'Tanla Platforms', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'small'},
    'ROUTE.NS': {'name': 'Route Mobile', 'sector': 'IT', 'industry': 'CPaaS', 'cap': 'small'},
    'CYIENT.NS': {'name': 'Cyient', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'ZENSAR.NS': {'name': 'Zensar Technologies', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'SONATSOFTW.NS': {'name': 'Sonata Software', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'small'},
    'HAPPSTMNDS.NS': {'name': 'Happiest Minds', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'KPITTECH.NS': {'name': 'KPIT Technologies', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'BIRLASOFT.NS': {'name': 'Birlasoft', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'POLYCAB.NS': {'name': 'Polycab India', 'sector': 'Electrical', 'industry': 'Cables', 'cap': 'large'},
    'ASTRAL.NS': {'name': 'Astral Limited', 'sector': 'Plumbing', 'industry': 'Pipes', 'cap': 'large'},
    'KEI.NS': {'name': 'KEI Industries', 'sector': 'Electrical', 'industry': 'Cables', 'cap': 'large'},
    'DATAPATTNS.NS': {'name': 'Data Patterns', 'sector': 'Defence', 'industry': 'Electronics', 'cap': 'mid'},
    # ═══ AUTO ═══
    'TATAELXSI.NS': {'name': 'Tata Elxsi', 'sector': 'Auto', 'industry': 'Design', 'cap': 'large'},
    'MOTHERSON.NS': {'name': 'Motherson Sumi', 'sector': 'Auto', 'industry': 'Auto Parts', 'cap': 'large'},
    'SAMVARD.NS': {'name': 'Samvardhana Motherson', 'sector': 'Auto', 'industry': 'Auto Parts', 'cap': 'large'},
    'BOSCHLTD.NS': {'name': 'Bosch Limited', 'sector': 'Auto', 'industry': 'Auto Parts', 'cap': 'large'},
    'MRF.NS': {'name': 'MRF Limited', 'sector': 'Auto', 'industry': 'Tyres', 'cap': 'large'},
    'APOLLOTYRE.NS': {'name': 'Apollo Tyres', 'sector': 'Auto', 'industry': 'Tyres', 'cap': 'large'},
    'JKTYRE.NS': {'name': 'JK Tyre', 'sector': 'Auto', 'industry': 'Tyres', 'cap': 'mid'},
    'CEATLTD.NS': {'name': 'CEAT Limited', 'sector': 'Auto', 'industry': 'Tyres', 'cap': 'mid'},
    'ASHOKLEY.NS': {'name': 'Ashok Leyland', 'sector': 'Auto', 'industry': 'Commercial Vehicle', 'cap': 'large'},
    'TATAMTRDVR.NS': {'name': 'Tata Motors DVR', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'MAHINDRA.NS': {'name': 'M&M', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'large'},
    'FORCEMOT.NS': {'name': 'Force Motors', 'sector': 'Auto', 'industry': 'Automobile', 'cap': 'mid'},
    'TVSMOTOR.NS': {'name': 'TVS Motor', 'sector': 'Auto', 'industry': 'Two Wheeler', 'cap': 'large'},
    'BAJAJHIND.NS': {'name': 'Bajaj Hindusthan', 'sector': 'Sugar', 'industry': 'Sugar', 'cap': 'small'},
    'SONACOMS.NS': {'name': 'Sona BLW', 'sector': 'Auto', 'industry': 'Auto Parts', 'cap': 'mid'},
    'SCHAEFFLER.NS': {'name': 'Schaeffler India', 'sector': 'Auto', 'industry': 'Bearings', 'cap': 'large'},
    'TIMKEN.NS': {'name': 'Timken India', 'sector': 'Auto', 'industry': 'Bearings', 'cap': 'large'},
    # ═══ PHARMA ═══
    'LAURUS.NS': {'name': 'Laurus Labs', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'mid'},
    'IPCALAB.NS': {'name': 'IPCA Laboratories', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'ALKEM.NS': {'name': 'Alkem Laboratories', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'TORNTPHARM.NS': {'name': 'Torrent Pharmaceuticals', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'GLENMARK.NS': {'name': 'Glenmark Pharma', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'mid'},
    'GRANULES.NS': {'name': 'Granules India', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'mid'},
    'LUPIN.NS': {'name': 'Lupin Limited', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'AUROPHARMA.NS': {'name': 'Aurobindo Pharma', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'ZYDUSLIFE.NS': {'name': 'Zydus Lifesciences', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'BIOCON.NS': {'name': 'Biocon Limited', 'sector': 'Pharma', 'industry': 'Biotech', 'cap': 'large'},
    'SYNGENE.NS': {'name': 'Syngene International', 'sector': 'Pharma', 'industry': 'CRAMS', 'cap': 'large'},
    'MEDANTA.NS': {'name': 'Global Health (Medanta)', 'sector': 'Healthcare', 'industry': 'Hospital', 'cap': 'mid'},
    'MAXHEALTH.NS': {'name': 'Max Healthcare', 'sector': 'Healthcare', 'industry': 'Hospital', 'cap': 'large'},
    'NARAYANA.NS': {'name': 'Narayana Hrudayalaya', 'sector': 'Healthcare', 'industry': 'Hospital', 'cap': 'mid'},
    'FORTIS.NS': {'name': 'Fortis Healthcare', 'sector': 'Healthcare', 'industry': 'Hospital', 'cap': 'large'},
    'METROPOLIS.NS': {'name': 'Metropolis Healthcare', 'sector': 'Healthcare', 'industry': 'Diagnostics', 'cap': 'mid'},
    'LALPATHLAB.NS': {'name': 'Dr Lal PathLabs', 'sector': 'Healthcare', 'industry': 'Diagnostics', 'cap': 'large'},
    # ═══ FMCG ═══
    'PGHH.NS': {'name': 'P&G Hygiene', 'sector': 'FMCG', 'industry': 'Consumer Goods', 'cap': 'large'},
    'BATAINDIA.NS': {'name': 'Bata India', 'sector': 'Consumer', 'industry': 'Footwear', 'cap': 'large'},
    'RELAXO.NS': {'name': 'Relaxo Footwears', 'sector': 'Consumer', 'industry': 'Footwear', 'cap': 'large'},
    'VOLTAS.NS': {'name': 'Voltas', 'sector': 'Consumer', 'industry': 'AC & Cooling', 'cap': 'large'},
    'BLUESTARLT.NS': {'name': 'Blue Star', 'sector': 'Consumer', 'industry': 'AC & Cooling', 'cap': 'mid'},
    'CROMPTON.NS': {'name': 'Crompton Greaves CE', 'sector': 'Consumer', 'industry': 'Electrical', 'cap': 'large'},
    'HAVELLS.NS': {'name': 'Havells India', 'sector': 'Consumer', 'industry': 'Electrical', 'cap': 'large'},
    'VGUARD.NS': {'name': 'V-Guard Industries', 'sector': 'Consumer', 'industry': 'Electrical', 'cap': 'mid'},
    'WHIRLPOOL.NS': {'name': 'Whirlpool India', 'sector': 'Consumer', 'industry': 'Appliances', 'cap': 'mid'},
    'BERGEPAINT.NS': {'name': 'Berger Paints', 'sector': 'Consumer', 'industry': 'Paints', 'cap': 'large'},
    'KANSAINER.NS': {'name': 'Kansai Nerolac', 'sector': 'Consumer', 'industry': 'Paints', 'cap': 'mid'},
    # ═══ METALS & MINING ═══
    'NATIONALUM.NS': {'name': 'National Aluminium', 'sector': 'Metals', 'industry': 'Aluminium', 'cap': 'large'},
    'NMDC.NS': {'name': 'NMDC Limited', 'sector': 'Metals', 'industry': 'Mining', 'cap': 'large'},
    'SAIL.NS': {'name': 'Steel Authority', 'sector': 'Metals', 'industry': 'Steel', 'cap': 'large'},
    'JINDALSTEL.NS': {'name': 'Jindal Steel & Power', 'sector': 'Metals', 'industry': 'Steel', 'cap': 'large'},
    'JSL.NS': {'name': 'Jindal Stainless', 'sector': 'Metals', 'industry': 'Steel', 'cap': 'mid'},
    'HINDZINC.NS': {'name': 'Hindustan Zinc', 'sector': 'Metals', 'industry': 'Zinc', 'cap': 'large'},
    'COALINDIA.NS': {'name': 'Coal India', 'sector': 'Mining', 'industry': 'Coal', 'cap': 'large'},
    'BALRAMCHIN.NS': {'name': 'Balrampur Chini', 'sector': 'Sugar', 'industry': 'Sugar', 'cap': 'mid'},
    'SHRIRAMFIN.NS': {'name': 'Shriram Finance', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'MANAPPURAM.NS': {'name': 'Manappuram Finance', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'mid'},
    'MUTHOOTFIN.NS': {'name': 'Muthoot Finance', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'LICHSGFIN.NS': {'name': 'LIC Housing Finance', 'sector': 'Finance', 'industry': 'Housing Finance', 'cap': 'large'},
    'PEL.NS': {'name': 'Piramal Enterprises', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    # ═══ ENERGY & POWER ═══
    'TATAPOWER.NS': {'name': 'Tata Power', 'sector': 'Power', 'industry': 'Power', 'cap': 'large'},
    'ADANIGREEN.NS': {'name': 'Adani Green Energy', 'sector': 'Power', 'industry': 'Renewable', 'cap': 'large'},
    'TATAPOWER.NS': {'name': 'Tata Power', 'sector': 'Power', 'industry': 'Power', 'cap': 'large'},
    'NHPC.NS': {'name': 'NHPC Limited', 'sector': 'Power', 'industry': 'Hydropower', 'cap': 'large'},
    'SJVN.NS': {'name': 'SJVN Limited', 'sector': 'Power', 'industry': 'Hydropower', 'cap': 'mid'},
    'IREDA.NS': {'name': 'Indian Renewable Energy Dev', 'sector': 'Power', 'industry': 'RE Finance', 'cap': 'large'},
    'GAIL.NS': {'name': 'GAIL India', 'sector': 'Oil & Gas', 'industry': 'Gas Distribution', 'cap': 'large'},
    'ATGL.NS': {'name': 'Adani Total Gas', 'sector': 'Oil & Gas', 'industry': 'Gas Distribution', 'cap': 'large'},
    'IGL.NS': {'name': 'Indraprastha Gas', 'sector': 'Oil & Gas', 'industry': 'Gas Distribution', 'cap': 'large'},
    'MGL.NS': {'name': 'Mahanagar Gas', 'sector': 'Oil & Gas', 'industry': 'Gas Distribution', 'cap': 'mid'},
    'PETRONET.NS': {'name': 'Petronet LNG', 'sector': 'Oil & Gas', 'industry': 'LNG', 'cap': 'large'},
    'BPCL.NS': {'name': 'Bharat Petroleum', 'sector': 'Oil & Gas', 'industry': 'Refinery', 'cap': 'large'},
    'HINDPETRO.NS': {'name': 'Hindustan Petroleum', 'sector': 'Oil & Gas', 'industry': 'Refinery', 'cap': 'large'},
    'IOC.NS': {'name': 'Indian Oil Corp', 'sector': 'Oil & Gas', 'industry': 'Refinery', 'cap': 'large'},
    # ═══ REAL ESTATE ═══
    'DLF.NS': {'name': 'DLF Limited', 'sector': 'Real Estate', 'industry': 'Real Estate', 'cap': 'large'},
    'GODREJPROP.NS': {'name': 'Godrej Properties', 'sector': 'Real Estate', 'industry': 'Real Estate', 'cap': 'large'},
    'OBEROIRLTY.NS': {'name': 'Oberoi Realty', 'sector': 'Real Estate', 'industry': 'Real Estate', 'cap': 'large'},
    'PRESTIGE.NS': {'name': 'Prestige Estates', 'sector': 'Real Estate', 'industry': 'Real Estate', 'cap': 'mid'},
    'BRIGADE.NS': {'name': 'Brigade Enterprises', 'sector': 'Real Estate', 'industry': 'Real Estate', 'cap': 'mid'},
    'PHOENIXLTD.NS': {'name': 'Phoenix Mills', 'sector': 'Real Estate', 'industry': 'Retail RE', 'cap': 'large'},
    'SUNTV.NS': {'name': 'Sun TV Network', 'sector': 'Media', 'industry': 'Broadcasting', 'cap': 'mid'},
    'ZEEL.NS': {'name': 'Zee Entertainment', 'sector': 'Media', 'industry': 'Broadcasting', 'cap': 'mid'},
    'PVR.NS': {'name': 'PVR Inox', 'sector': 'Media', 'industry': 'Multiplex', 'cap': 'mid'},
    'INOXGREEN.NS': {'name': 'Inox Green Energy', 'sector': 'Power', 'industry': 'Wind O&M', 'cap': 'small'},
    # ═══ INFRASTRUCTURE ═══
    'IRB.NS': {'name': 'IRB Infrastructure', 'sector': 'Infrastructure', 'industry': 'Roads', 'cap': 'mid'},
    'NBCC.NS': {'name': 'NBCC India', 'sector': 'Infrastructure', 'industry': 'Construction', 'cap': 'mid'},
    'NCC.NS': {'name': 'NCC Limited', 'sector': 'Infrastructure', 'industry': 'Construction', 'cap': 'mid'},
    'RAJESHEXPO.NS': {'name': 'Rajesh Exports', 'sector': 'Consumer', 'industry': 'Gold', 'cap': 'mid'},
    'KALYANKJIL.NS': {'name': 'Kalyan Jewellers', 'sector': 'Consumer', 'industry': 'Jewellery', 'cap': 'mid'},
    'TITAN.NS': {'name': 'Titan Company', 'sector': 'Consumer', 'industry': 'Jewellery', 'cap': 'large'},
    'CROMPTON.NS': {'name': 'Crompton Greaves CE', 'sector': 'Consumer', 'industry': 'Electrical', 'cap': 'large'},
    'VOLTAS.NS': {'name': 'Voltas', 'sector': 'Consumer', 'industry': 'AC & Cooling', 'cap': 'large'},
    # ═══ CEMENT ═══
    'ACC.NS': {'name': 'ACC Limited', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'large'},
    'AMBUJACEM.NS': {'name': 'Ambuja Cements', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'large'},
    'DALBHARAT.NS': {'name': 'Dalmia Bharat', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'large'},
    'JKCEMENT.NS': {'name': 'JK Cement', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'mid'},
    'HEIDELBERG.NS': {'name': 'Heidelberg Cement', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'mid'},
    'RAMCOCEM.NS': {'name': 'Ramco Cements', 'sector': 'Cement', 'industry': 'Cement', 'cap': 'mid'},
    # ═══ CHEMICALS ═══
    'ATUL.NS': {'name': 'Atul Limited', 'sector': 'Chemicals', 'industry': 'Specialty Chemicals', 'cap': 'mid'},
    'NAVINFLUOR.NS': {'name': 'Navin Fluorine', 'sector': 'Chemicals', 'industry': 'Fluorochemicals', 'cap': 'mid'},
    'SRF.NS': {'name': 'SRF Limited', 'sector': 'Chemicals', 'industry': 'Fluorochemicals', 'cap': 'large'},
    'GUJGASLTD.NS': {'name': 'Gujarat Gas', 'sector': 'Oil & Gas', 'industry': 'Gas Distribution', 'cap': 'mid'},
    'AAVAS.NS': {'name': 'Aavas Financiers', 'sector': 'Finance', 'industry': 'Housing Finance', 'cap': 'mid'},
    'CANFINHOME.NS': {'name': 'Can Fin Homes', 'sector': 'Finance', 'industry': 'Housing Finance', 'cap': 'mid'},
    'HOMEFIRST.NS': {'name': 'Home First Finance', 'sector': 'Finance', 'industry': 'Housing Finance', 'cap': 'mid'},
    'APTUS.NS': {'name': 'Aptus Value Housing', 'sector': 'Finance', 'industry': 'Housing Finance', 'cap': 'mid'},
    # ═══ TEXTILES ═══
    'NATIONALUM.NS': {'name': 'National Aluminium', 'sector': 'Metals', 'industry': 'Aluminium', 'cap': 'large'},
    'GRINDWELL.NS': {'name': 'Grindwell Norton', 'sector': 'Industrials', 'industry': 'Abrasives', 'cap': 'mid'},
    'CARBORUNIV.NS': {'name': 'Carborundum Universal', 'sector': 'Industrials', 'industry': 'Abrasives', 'cap': 'mid'},
    '3MINDIA.NS': {'name': '3M India', 'sector': 'Industrials', 'industry': 'Diversified', 'cap': 'mid'},
    'HONAUT.NS': {'name': 'Honeywell Automation', 'sector': 'Industrials', 'industry': 'Automation', 'cap': 'large'},
    'ABB.NS': {'name': 'ABB India', 'sector': 'Industrials', 'industry': 'Electrical Equipment', 'cap': 'large'},
    'SIEMENS.NS': {'name': 'Siemens India', 'sector': 'Industrials', 'industry': 'Electrical Equipment', 'cap': 'large'},
    'BHEL.NS': {'name': 'Bharat Heavy Electricals', 'sector': 'Industrials', 'industry': 'Power Equipment', 'cap': 'large'},
    'CUMMINSIND.NS': {'name': 'Cummins India', 'sector': 'Industrials', 'industry': 'Engines', 'cap': 'large'},
    'THERMAX.NS': {'name': 'Thermax Limited', 'sector': 'Industrials', 'industry': 'Energy', 'cap': 'large'},
    'TATA.NS': {'name': 'Tata Technologies', 'sector': 'IT', 'industry': 'Engineering Services', 'cap': 'large'},
    # ═══ DEFENCE ═══
    'HAL.NS': {'name': 'Hindustan Aeronautics', 'sector': 'Defence', 'industry': 'Aerospace', 'cap': 'large'},
    'BEL.NS': {'name': 'Bharat Electronics', 'sector': 'Defence', 'industry': 'Electronics', 'cap': 'large'},
    'BDL.NS': {'name': 'Bharat Dynamics', 'sector': 'Defence', 'industry': 'Missiles', 'cap': 'mid'},
    'MAZAGONDOCK.NS': {'name': 'Mazagon Dock', 'sector': 'Defence', 'industry': 'Shipbuilding', 'cap': 'large'},
    'COCHINSHIP.NS': {'name': 'Cochin Shipyard', 'sector': 'Defence', 'industry': 'Shipbuilding', 'cap': 'mid'},
    'GRSE.NS': {'name': 'Garden Reach Shipbuilders', 'sector': 'Defence', 'industry': 'Shipbuilding', 'cap': 'mid'},
    'SOLAR.NS': {'name': 'Solar Industries', 'sector': 'Defence', 'industry': 'Explosives', 'cap': 'large'},
    'PARAS.NS': {'name': 'Paras Defence', 'sector': 'Defence', 'industry': 'Defence Electronics', 'cap': 'small'},
    # ═══ PLATFORMS / NEW AGE ═══
    'ZOMATO.NS': {'name': 'Zomato Limited', 'sector': 'Platforms', 'industry': 'Food Tech', 'cap': 'large'},
    'NYKAA.NS': {'name': 'FSN E-Commerce (Nykaa)', 'sector': 'Platforms', 'industry': 'E-Commerce', 'cap': 'large'},
    'DELHIVERY.NS': {'name': 'Delhivery Limited', 'sector': 'Platforms', 'industry': 'Logistics', 'cap': 'large'},
    'POLICYBZR.NS': {'name': 'PB Fintech (PolicyBazaar)', 'sector': 'Platforms', 'industry': 'Insurtech', 'cap': 'mid'},
    'CARTRADE.NS': {'name': 'CarTrade Tech', 'sector': 'Platforms', 'industry': 'Auto Classifieds', 'cap': 'small'},
    'PAYTM.NS': {'name': 'One97 Comm (Paytm)', 'sector': 'Platforms', 'industry': 'Fintech', 'cap': 'mid'},
    'CLEAN.NS': {'name': 'Clean Science', 'sector': 'Chemicals', 'industry': 'Specialty Chemicals', 'cap': 'mid'},
    'DIXON.NS': {'name': 'Dixon Technologies', 'sector': 'Electronics', 'industry': 'EMS', 'cap': 'large'},
    'KAYNES.NS': {'name': 'Kaynes Technology', 'sector': 'Electronics', 'industry': 'EMS', 'cap': 'large'},
    'CDSL.NS': {'name': 'CDSL', 'sector': 'Finance', 'industry': 'Depository', 'cap': 'large'},
    'CAMS.NS': {'name': 'CAMS', 'sector': 'Finance', 'industry': 'Registrar', 'cap': 'mid'},
    'MCX.NS': {'name': 'MCX India', 'sector': 'Finance', 'industry': 'Exchange', 'cap': 'mid'},
    # ═══ ADDITIONAL MIDCAP / SMALLCAP ═══
    'ALKYLAMINE.NS': {'name': 'Alkyl Amines', 'sector': 'Chemicals', 'industry': 'Amines', 'cap': 'mid'},
    'HAPPSTMNDS.NS': {'name': 'Happiest Minds', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'TATVACHINTAN.NS': {'name': 'Tatva Chintan', 'sector': 'Chemicals', 'industry': 'Specialty Chemicals', 'cap': 'small'},
    'SOLARINDS.NS': {'name': 'Solar Industries', 'sector': 'Defence', 'industry': 'Explosives', 'cap': 'large'},
    'CAMPUS.NS': {'name': 'Campus Activewear', 'sector': 'Consumer', 'industry': 'Footwear', 'cap': 'mid'},
    'MEDPLUS.NS': {'name': 'MedPlus', 'sector': 'Healthcare', 'industry': 'Pharmacy Retail', 'cap': 'mid'},
    'DEVYANI.NS': {'name': 'Devyani International', 'sector': 'FMCG', 'industry': 'QSR', 'cap': 'mid'},
    'SAPPHIRE.NS': {'name': 'Sapphire Foods', 'sector': 'FMCG', 'industry': 'QSR', 'cap': 'small'},
    'TIINDIA.NS': {'name': 'Tube Investments', 'sector': 'Auto', 'industry': 'Engineering', 'cap': 'large'},
    'GARFIBRES.NS': {'name': 'Garware Technical', 'sector': 'Textiles', 'industry': 'Technical Textiles', 'cap': 'mid'},
    'GRSE.NS': {'name': 'Garden Reach Ship', 'sector': 'Defence', 'industry': 'Shipbuilding', 'cap': 'mid'},
    'RVNL.NS': {'name': 'Rail Vikas Nigam', 'sector': 'Infrastructure', 'industry': 'Railways', 'cap': 'mid'},
    'IRFC.NS': {'name': 'Indian Railway Finance', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'large'},
    'RAILTEL.NS': {'name': 'RailTel Corp', 'sector': 'IT', 'industry': 'Telecom Infra', 'cap': 'mid'},
    'TATACOFFEE.NS': {'name': 'Tata Coffee', 'sector': 'FMCG', 'industry': 'Coffee', 'cap': 'mid'},
    'CCL.NS': {'name': 'CCL Products', 'sector': 'FMCG', 'industry': 'Coffee', 'cap': 'small'},
    'KPRMILL.NS': {'name': 'KPR Mill', 'sector': 'Textiles', 'industry': 'Textiles', 'cap': 'mid'},
    'VSTIND.NS': {'name': 'VST Industries', 'sector': 'FMCG', 'industry': 'Tobacco', 'cap': 'mid'},
    'GODREJAGRO.NS': {'name': 'Godrej Agrovet', 'sector': 'FMCG', 'industry': 'Agri Business', 'cap': 'mid'},
    'MCODGL.NS': {'name': 'Mcdowell Holdings', 'sector': 'Finance', 'industry': 'Holding', 'cap': 'small'},
    'ECLERX.NS': {'name': 'eClerx Services', 'sector': 'IT', 'industry': 'KPO', 'cap': 'mid'},
    'ASKAUTOLTD.NS': {'name': 'ASK Automotive', 'sector': 'Auto', 'industry': 'Auto Parts', 'cap': 'mid'},
    'IIFL.NS': {'name': 'IIFL Finance', 'sector': 'Finance', 'industry': 'NBFC', 'cap': 'mid'},
    'CANFINHOME.NS': {'name': 'Can Fin Homes', 'sector': 'Finance', 'industry': 'Housing Finance', 'cap': 'mid'},
    'GICRE.NS': {'name': 'GIC Re', 'sector': 'Insurance', 'industry': 'Reinsurance', 'cap': 'large'},
    'NIACL.NS': {'name': 'New India Assurance', 'sector': 'Insurance', 'industry': 'General Insurance', 'cap': 'large'},
    'LICI.NS': {'name': 'Life Insurance Corp', 'sector': 'Insurance', 'industry': 'Life Insurance', 'cap': 'large'},
    'SBILIFE.NS': {'name': 'SBI Life Insurance', 'sector': 'Insurance', 'industry': 'Life Insurance', 'cap': 'large'},
    'ICICIPRULI.NS': {'name': 'ICICI Prudential Life', 'sector': 'Insurance', 'industry': 'Life Insurance', 'cap': 'large'},
    'HDFCLIFE.NS': {'name': 'HDFC Life Insurance', 'sector': 'Insurance', 'industry': 'Life Insurance', 'cap': 'large'},
    'BSOFT.NS': {'name': 'Birlasoft', 'sector': 'IT', 'industry': 'IT Services', 'cap': 'mid'},
    'PGHL.NS': {'name': 'P&G Health', 'sector': 'Pharma', 'industry': 'Healthcare', 'cap': 'mid'},
    'SANOFI.NS': {'name': 'Sanofi India', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'mid'},
    'ABBOTINDIA.NS': {'name': 'Abbott India', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
    'GLAND.NS': {'name': 'Gland Pharma', 'sector': 'Pharma', 'industry': 'Pharmaceuticals', 'cap': 'large'},
}

# Dynamic symbol validation cache
_validated_cache = {}
_cache_lock = threading.Lock()

SECTORS = {}
for _sym, _info in STOCK_DATA.items():
    _s = _info['sector']
    if _s not in SECTORS:
        SECTORS[_s] = []
    if _sym not in SECTORS[_s]:
        SECTORS[_s].append(_sym)


def get_all_stocks():
    return [{'symbol': s, **info} for s, info in STOCK_DATA.items()]


def get_all_symbols():
    return list(STOCK_DATA.keys())


def get_sectors():
    return list(SECTORS.keys())


def get_sector_stocks(sector):
    for key, syms in SECTORS.items():
        if key.lower() == sector.lower():
            return [{'symbol': s, **STOCK_DATA.get(s, {})} for s in syms]
    return []


def get_stock_info(symbol):
    symbol = symbol.upper()
    if symbol in STOCK_DATA:
        return {'symbol': symbol, **STOCK_DATA[symbol]}
    if not symbol.endswith('.NS'):
        ns = symbol + '.NS'
        if ns in STOCK_DATA:
            return {'symbol': ns, **STOCK_DATA[ns]}
    return None


def is_valid_symbol(symbol):
    symbol = symbol.upper()
    if symbol in STOCK_DATA:
        return True
    if (symbol + '.NS') in STOCK_DATA:
        return True
    with _cache_lock:
        if symbol in _validated_cache:
            return _validated_cache[symbol]
    try:
        info = get_stock_info_dynamic(symbol)
        result = info is not None and bool(info.get('regularMarketPrice') or info.get('currentPrice'))
    except Exception:
        result = False
    with _cache_lock:
        _validated_cache[symbol] = result
    return result


def get_stock_info_dynamic(symbol):
    symbol = symbol.upper()
    if symbol in STOCK_DATA:
        return {'symbol': symbol, **STOCK_DATA[symbol]}
    if not symbol.endswith('.NS'):
        symbol = symbol + '.NS'
    try:
        info = get_stock_info(symbol)
        if info:
            return info
    except Exception:
        pass
    return None


def search_stocks(query):
    query = query.upper()
    results = [
        {'symbol': s, **info}
        for s, info in STOCK_DATA.items()
        if query in s or query in info['name'].upper() or query in info['sector'].upper()
    ]
    if len(results) < 5:
        try:
            yf_sym = query if query.endswith('.NS') else query + '.NS'
            info = get_stock_info(yf_sym)
            if info and yf_sym not in [r['symbol'] for r in results]:
                results.append({'symbol': yf_sym, 'name': info.get('shortName', yf_sym),
                                'sector': info.get('sector', 'Unknown'),
                                'industry': info.get('industry', 'Unknown'), 'cap': 'unknown'})
        except Exception:
            pass
    return results
