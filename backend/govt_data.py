# Government Schemes and Loans data - ported from Node.js

SCHEMES = [
    {
        "id": "pmfby",
        "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "category": "crop_insurance",
        "eligibility": {
            "lossTypes": ["disease", "pest", "flood", "drought"],
            "lossSeverity": ["low", "medium", "high"],
            "states": "all",
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Coverage against crop loss due to natural calamities, pests, and diseases. Premium subsidy provided by government.",
        "requiredDocuments": [
            "Land ownership documents / Tenancy agreement",
            "Bank account details",
            "Identity proof (as per scheme norms)",
            "Crop sowing certificate",
            "Premium payment receipt"
        ],
        "applicationChannel": "Banks / Common Service Centers (CSC) / Insurance companies",
        "officialLink": "https://pmfby.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "pmkisan",
        "name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
        "category": "income_support",
        "eligibility": {
            "lossTypes": ["any"],
            "lossSeverity": ["any"],
            "states": "all",
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Financial assistance of ₹2,000 every four months directly into farmer's bank account",
        "requiredDocuments": [
            "Land ownership documents",
            "Identity proof (as per scheme norms)",
            "Bank account with Aadhaar linkage",
            "Mobile number"
        ],
        "applicationChannel": "Online portal / Common Service Centers / Agriculture Department",
        "officialLink": "https://pmkisan.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "soil_health_card",
        "name": "Soil Health Card Scheme",
        "category": "advisory",
        "eligibility": {
            "lossTypes": ["disease", "pest"],
            "lossSeverity": ["low", "medium", "high"],
            "states": "all",
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Free soil testing and customized fertilizer recommendations to improve soil health and crop yield",
        "requiredDocuments": [
            "Land ownership documents",
            "Identity proof (as per scheme norms)",
            "Soil sample from the field"
        ],
        "applicationChannel": "Agriculture Department / Soil Testing Laboratories / Krishi Vigyan Kendras",
        "officialLink": "https://soilhealth.dac.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "state_compensation_andhra",
        "name": "Andhra Pradesh Crop Loss Compensation Scheme",
        "category": "state_crop_loss_relief",
        "eligibility": {
            "lossTypes": ["flood", "drought", "pest", "disease"],
            "lossSeverity": ["medium", "high"],
            "states": ["Andhra Pradesh", "AP"],
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Financial compensation based on extent of crop loss and damaged area",
        "requiredDocuments": [
            "Land records",
            "Crop loss assessment certificate from Agriculture Officer",
            "Bank account details",
            "Identity proof"
        ],
        "applicationChannel": "Gram Panchayat / Agriculture Department / Online portal",
        "officialLink": "https://www.apagrisnet.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "state_compensation_punjab",
        "name": "Punjab Crop Loss Compensation Scheme",
        "category": "state_crop_loss_relief",
        "eligibility": {
            "lossTypes": ["flood", "drought", "pest", "disease"],
            "lossSeverity": ["medium", "high"],
            "states": ["Punjab", "PB"],
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Direct compensation for verified crop losses",
        "requiredDocuments": [
            "Land ownership proof",
            "Damage assessment report",
            "Bank account details",
            "Identity proof (as per scheme norms)"
        ],
        "applicationChannel": "Tehsil office / Agriculture Department / Online portal",
        "officialLink": "https://www.punjab.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "state_compensation_maharashtra",
        "name": "Maharashtra Crop Loss Relief Scheme",
        "category": "state_crop_loss_relief",
        "eligibility": {
            "lossTypes": ["flood", "drought", "pest", "disease"],
            "lossSeverity": ["medium", "high"],
            "states": ["Maharashtra", "MH"],
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "State government compensation for crop damage",
        "requiredDocuments": [
            "7/12 extract (land records)",
            "Crop loss certificate",
            "Bank passbook",
            "Photo ID"
        ],
        "applicationChannel": "Taluka office / Agriculture Department / Aaple Sarkar portal",
        "officialLink": "https://krishi.maharashtra.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "state_compensation_karnataka",
        "name": "Karnataka Natural Calamity Relief Scheme",
        "category": "state_crop_loss_relief",
        "eligibility": {
            "lossTypes": ["flood", "drought", "pest", "disease"],
            "lossSeverity": ["medium", "high"],
            "states": ["Karnataka", "KA"],
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Financial assistance for farmers affected by calamities",
        "requiredDocuments": [
            "RTC (Record of Rights)",
            "Loss assessment certificate",
            "Bank details",
            "Identity proof (as per scheme norms)"
        ],
        "applicationChannel": "Taluk office / Agriculture Department / Seva Sindhu portal",
        "officialLink": "https://raitamitra.karnataka.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "state_compensation_telangana",
        "name": "Telangana Crop Insurance and Relief Scheme",
        "category": "state_crop_loss_relief",
        "eligibility": {
            "lossTypes": ["flood", "drought", "pest", "disease"],
            "lossSeverity": ["medium", "high"],
            "states": ["Telangana", "TG", "TS"],
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Compensation and relief measures for crop damage",
        "requiredDocuments": [
            "Pattadar passbook",
            "Crop damage certificate",
            "Bank account details",
            "Identity proof"
        ],
        "applicationChannel": "Mandal office / Agriculture Department / TS Online portal",
        "officialLink": "https://agriculture.telangana.gov.in/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    }
]

LOANS = [
    {
        "id": "kcc",
        "name": "Kisan Credit Card (KCC)",
        "category": "credit_facility",
        "eligibility": {
            "lossTypes": ["disease", "pest", "flood", "drought"],
            "lossSeverity": ["low", "medium", "high"],
            "states": "all",
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Flexible credit limit, simple documentation, low interest rates (4-7% with subsidy), insurance coverage",
        "interestRate": "4% per annum (with interest subvention up to ₹3 lakh)",
        "loanAmount": "Based on scale of finance and cropping pattern",
        "repaymentPeriod": "Up to 5 years with yearly renewal",
        "requiredDocuments": [
            "Land ownership documents / Tenancy certificate",
            "Identity proof (as per bank norms)",
            "Address proof",
            "Recent passport-size photographs",
            "Bank account details"
        ],
        "applicationChannel": "Commercial Banks / Regional Rural Banks / Cooperative Banks",
        "officialLink": "https://www.nabard.org/content1.aspx?id=570&catid=8&mid=530",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "miss",
        "name": "Modified Interest Subvention Scheme (MISS)",
        "category": "interest_subsidy",
        "eligibility": {
            "lossTypes": ["disease", "pest", "flood", "drought"],
            "lossSeverity": ["low", "medium", "high"],
            "states": "all",
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Interest rate reduced to 4% per annum for loans up to ₹3 lakh. Additional 3% interest subvention on prompt repayment",
        "interestRate": "Effective interest rate up to 4% per annum on timely repayment (for loans up to ₹3 lakh)",
        "loanAmount": "Up to ₹3 lakh",
        "repaymentPeriod": "Short-term (within one year)",
        "requiredDocuments": [
            "KCC or agricultural loan account",
            "Land documents",
            "Identity proof (as per bank norms)",
            "Bank account details"
        ],
        "applicationChannel": "Banks (through existing KCC or crop loan account)",
        "officialLink": "https://agricoop.nic.in/en/Interest",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    },
    {
        "id": "agriculture_term_loan",
        "name": "Government-backed Agriculture Term Loan (Advisory Category)",
        "category": "recovery_loan",
        "eligibility": {
            "lossTypes": ["flood", "drought", "disease", "pest"],
            "lossSeverity": ["medium", "high"],
            "states": "all",
            "landholdingCategories": ["small", "marginal", "others"],
            "cropTypes": "all"
        },
        "benefits": "Lower interest rates for agriculture sector, flexible repayment schedule, government subsidies on certain equipment",
        "interestRate": "7-9% per annum (varies by bank and scheme)",
        "loanAmount": "₹50,000 to ₹25 lakh (based on requirement)",
        "repaymentPeriod": "3 to 7 years with moratorium period",
        "requiredDocuments": [
            "Land ownership proof",
            "Project report / Purchase quotation",
            "Income proof / previous loan history",
            "Identity and address proof (as per bank norms)",
            "Crop loss certificate (if applicable)"
        ],
        "applicationChannel": "Nationalized Banks / Regional Rural Banks / Cooperative Banks",
        "officialLink": "https://www.nabard.org/",
        "disclaimer": "Final eligibility and approval depend on government authorities and financial institutions."
    }
]
