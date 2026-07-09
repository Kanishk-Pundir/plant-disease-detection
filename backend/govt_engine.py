"""Government Schemes & Loans rule-based matching engine.
Ported from Node.js to Python."""

from govt_data import SCHEMES, LOANS

STATE_ALIASES = {
    "andhra pradesh": ["ap"],
    "punjab": ["pb"],
    "maharashtra": ["mh"],
    "karnataka": ["ka"],
    "telangana": ["tg", "ts"],
    "uttar pradesh": ["up"],
    "madhya pradesh": ["mp"],
    "tamil nadu": ["tn"],
    "gujarat": ["gj"],
    "rajasthan": ["rj"],
    "bihar": ["br"],
    "kerala": ["kl"],
    "haryana": ["hr"],
    "west bengal": ["wb"],
}

UNIVERSALS = {"all", "any"}


def normalize_state(s):
    return str(s or "").strip().lower()


def get_state_forms(state_str):
    norm = normalize_state(state_str)
    return [norm] + STATE_ALIASES.get(norm, [])


def includes_or_universal(field, value):
    """Return True if field covers 'all'/'any' or contains value (case-insensitive)."""
    if field is None:
        return False
    if isinstance(field, str):
        return field.lower() in UNIVERSALS or (value and field.lower() == str(value).lower())
    if isinstance(field, list):
        lowered = [str(v).lower() for v in field]
        if any(v in UNIVERSALS for v in lowered):
            return True
        return value and str(value).lower() in lowered
    return False


def is_universal(field):
    """Return True if field is 'all' or 'any' (string or list containing them)."""
    if field is None:
        return False
    if isinstance(field, str):
        return field.lower() in UNIVERSALS
    if isinstance(field, list):
        return any(str(v).lower() in UNIVERSALS for v in field)
    return False


def check_state_match(eligible_states, farmer_state):
    if is_universal(eligible_states):
        return True
    if not farmer_state:
        return False
    farmer_forms = get_state_forms(farmer_state)
    states_list = eligible_states if isinstance(eligible_states, list) else [eligible_states]
    for s in states_list:
        eligible_forms = get_state_forms(s)
        for f in farmer_forms:
            for e in eligible_forms:
                fn = normalize_state(f)
                en = normalize_state(e)
                if fn == en or fn in en or en in fn:
                    return True
    return False


def validate_farmer_input(data):
    errors = []
    if not data.get('cropType') or not str(data['cropType']).strip():
        errors.append('cropType is required')
    valid_loss_types = {'disease', 'pest', 'flood', 'drought', 'any'}
    if not data.get('lossType') or str(data['lossType']).strip().lower() not in valid_loss_types:
        errors.append(f'lossType must be one of: {", ".join(sorted(valid_loss_types))}')
    valid_severities = {'low', 'medium', 'high'}
    if not data.get('lossSeverity') or str(data['lossSeverity']).strip().lower() not in valid_severities:
        errors.append(f'lossSeverity must be one of: {", ".join(sorted(valid_severities))}')
    if not data.get('state') or not str(data['state']).strip():
        errors.append('state is required')
    return {'isValid': len(errors) == 0, 'errors': errors}


def sanitize_input(data):
    return {
        'cropType': str(data.get('cropType') or '').strip().lower(),
        'detectedDisease': str(data.get('detectedDisease') or '').strip(),
        'lossType': str(data.get('lossType') or '').strip().lower(),
        'lossSeverity': str(data.get('lossSeverity') or '').strip().lower(),
        'state': str(data.get('state') or '').strip().lower(),
        'landholdingCategory': str(data.get('landholdingCategory') or '').strip().lower() or None,
        'language': str(data.get('language') or 'en').strip().lower(),
    }


# ---------------------------------------------------------------------------
# Translation strings (Multilingual: English, Hindi, Kannada supported in UI, let's map them!)
# ---------------------------------------------------------------------------
_TRANSLATIONS = {
    'en': {
        'COVERS_DISEASE': 'Covers disease loss',
        'COVERS_PEST': 'Covers pest damage',
        'COVERS_FLOOD': 'Covers flood damage',
        'COVERS_DROUGHT': 'Covers drought loss',
        'APPLICABLE_HIGH_SEVERITY': 'Applicable for high severity losses',
        'APPLICABLE_MEDIUM_SEVERITY': 'Applicable for medium severity losses',
        'APPLICABLE_ANY_SEVERITY': 'Applicable for any severity level',
        'AVAILABLE_NATIONWIDE': 'Available across all states',
        'AVAILABLE_IN_STATE': 'Available in {state}',
        'SUITABLE_SMALL': 'Suitable for small landholders',
        'SUITABLE_MARGINAL': 'Suitable for marginal landholders',
        'SUITABLE_OTHERS': 'Suitable for other landholding categories',
        'PROVIDES_INSURANCE': 'Provides insurance coverage for future protection',
        'PROVIDES_INCOME_SUPPORT': 'Provides direct income support to farmers',
        'PROVIDES_ADVISORY': 'Provides advisory and soil health guidance',
        'QUICK_ACCESS': 'Quick access to working capital for next crop season',
        'PRIORITY_LENDING': 'Priority lending for small and marginal farmers',
        'FLEXIBLE_CREDIT': 'Flexible credit with low documentation and insurance coverage',
        'RECOVERS_FROM_LOSS': 'Supports recovery from crop loss',
        'LOW_INTEREST': 'Low interest rates with government subsidy',
        'SUITABLE_FOR_RECOVERY': 'Suitable for crop recovery and rehabilitation',
        'MISS_ADVISORY': 'Applicable if you avail a short-term crop loan or KCC and repay on time',
        'AGTL_ADVISORY': 'Available through banks; eligibility depends on bank policies and credit history',
        'SYSTEM_DISCLAIMER': 'This is an advisory system only. Final eligibility and approval depend on government authorities and financial institutions.',
        'SYSTEM_NOTE': 'This system does not collect Aadhaar, bank account numbers, or biometric data.',
        'VISIT_OFFICIAL_PORTAL': 'For complete details and latest updates, visit the official government portal.',
    },
    'hi': {
        'COVERS_DISEASE': 'फसल की बीमारी से नुकसान को कवर करता है',
        'COVERS_PEST': 'कीट क्षति को कवर करता है',
        'COVERS_FLOOD': 'बाढ़ क्षति को कवर करता है',
        'COVERS_DROUGHT': 'सूखे के नुकसान को कवर करता है',
        'APPLICABLE_HIGH_SEVERITY': 'गंभीर नुकसान के लिए लागू',
        'APPLICABLE_MEDIUM_SEVERITY': 'मध्यम नुकसान के लिए लागू',
        'APPLICABLE_ANY_SEVERITY': 'किसी भी गंभीरता के स्तर के लिए लागू',
        'AVAILABLE_NATIONWIDE': 'सभी राज्यों में उपलब्ध',
        'AVAILABLE_IN_STATE': '{state} में उपलब्ध',
        'SUITABLE_SMALL': 'छोटे जोत वाले किसानों के लिए उपयुक्त',
        'SUITABLE_MARGINAL': 'सीमांत किसानों के लिए उपयुक्त',
        'SUITABLE_OTHERS': 'अन्य भूमि धारकों के लिए उपयुक्त',
        'PROVIDES_INSURANCE': 'भविष्य की सुरक्षा के लिए फसल बीमा कवरेज प्रदान करता है',
        'PROVIDES_INCOME_SUPPORT': 'किसानों को सीधे आय सहायता प्रदान करता है',
        'PROVIDES_ADVISORY': 'मृदा स्वास्थ्य और फसल मार्गदर्शन प्रदान करता है',
        'QUICK_ACCESS': 'अगले फसल सीजन के लिए कार्यशील पूंजी तक त्वरित पहुंच',
        'PRIORITY_LENDING': 'छोटे और सीमांत किसानों के लिए प्राथमिकता ऋण',
        'FLEXIBLE_CREDIT': 'कम दस्तावेजों और बीमा कवरेज के साथ लचीला ऋण',
        'RECOVERS_FROM_LOSS': 'फसल के नुकसान से उबरने में सहायता करता है',
        'LOW_INTEREST': 'सरकारी सब्सिडी के साथ कम ब्याज दरें',
        'SUITABLE_FOR_RECOVERY': 'फसल सुधार और पुनर्वास के लिए उपयुक्त',
        'MISS_ADVISORY': 'लागू होगा यदि आप अल्पकालिक फसल ऋण या केसीसी लेते हैं और समय पर चुकाते हैं',
        'AGTL_ADVISORY': 'बैंकों के माध्यम से उपलब्ध; पात्रता बैंक नीतियों पर निर्भर करती है',
        'SYSTEM_DISCLAIMER': 'यह केवल एक सलाहकार प्रणाली है। अंतिम पात्रता सरकारी अधिकारियों और वित्तीय संस्थानों पर निर्भर करती है।',
        'SYSTEM_NOTE': 'यह प्रणाली आधार, बैंक खाता संख्या या बायोमेट्रिक डेटा एकत्र नहीं करती है।',
        'VISIT_OFFICIAL_PORTAL': 'पूरी जानकारी के लिए आधिकारिक सरकारी पोर्टल पर जाएं।',
    },
    'kn': {
        'COVERS_DISEASE': 'ಬೆಳೆ ರೋಗದ ನಷ್ಟವನ್ನು ಭರಿಸುತ್ತದೆ',
        'COVERS_PEST': 'ಕೀಟ ಹಾನಿಯನ್ನು ಭರಿಸುತ್ತದೆ',
        'COVERS_FLOOD': 'ಪ್ರವಾಹ ಹಾನಿಯನ್ನು ಭರಿಸುತ್ತದೆ',
        'COVERS_DROUGHT': 'ಬರಗಾಲದ ನಷ್ಟವನ್ನು ಭರಿಸುತ್ತದೆ',
        'APPLICABLE_HIGH_SEVERITY': 'ಹೆಚ್ಚಿನ ತೀವ್ರತೆಯ ನಷ್ಟಗಳಿಗೆ ಅನ್ವಯಿಸುತ್ತದೆ',
        'APPLICABLE_MEDIUM_SEVERITY': 'ಮಧ್ಯಮ ತೀವ್ರತೆಯ ನಷ್ಟಗಳಿಗೆ ಅನ್ವಯಿಸುತ್ತದೆ',
        'APPLICABLE_ANY_SEVERITY': 'ಯಾವುದೇ ತೀವ್ರತೆಯ ನಷ್ಟಕ್ಕೆ ಅನ್ವಯಿಸುತ್ತದೆ',
        'AVAILABLE_NATIONWIDE': 'ಎಲ್ಲಾ ರಾಜ್ಯಗಳಲ್ಲೂ ಲಭ್ಯವಿದೆ',
        'AVAILABLE_IN_STATE': '{state} ರಾಜ್ಯದಲ್ಲಿ ಲಭ್ಯವಿದೆ',
        'SUITABLE_SMALL': 'ಸಣ್ಣ ಭೂಹಿಡುವಳಿದಾರರಿಗೆ ಸೂಕ್ತವಾಗಿದೆ',
        'SUITABLE_MARGINAL': 'ಅತಿ ಸಣ್ಣ ಭೂಹಿಡುವಳಿದಾರರಿಗೆ ಸೂಕ್ತವಾಗಿದೆ',
        'SUITABLE_OTHERS': 'ಇತರ ಭೂಹಿಡುವಳಿದಾರರಿಗೆ ಸೂಕ್ತವಾಗಿದೆ',
        'PROVIDES_INSURANCE': 'ಭವಿष्यದ ರಕ್ಷಣೆಗಾಗಿ ಬೆಳೆ ವಿಮಾ ಸೌಲಭ್ಯವನ್ನು ಒದಗಿಸುತ್ತದೆ',
        'PROVIDES_INCOME_SUPPORT': 'ರೈತರಿಗೆ ನೇರ ಆದಾಯ ಬೆಂಬಲವನ್ನು ಒದಗಿಸುತ್ತದೆ',
        'PROVIDES_ADVISORY': 'ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಮತ್ತು ಕೃಷಿ ಸಲಹೆಗಳನ್ನು ಒದಗಿಸುತ್ತದೆ',
        'QUICK_ACCESS': 'ಮುಂದಿನ ಬೆಳೆ ಹಂಗಾಮಿಗಾಗಿ ತ್ವರಿತ ಸಾಲದ ಸೌಲಭ್ಯ',
        'PRIORITY_LENDING': 'ಸಣ್ಣ ಮತ್ತು ಅತಿ ಸಣ್ಣ ರೈತರಿಗೆ ಆದ್ಯತೆಯ ಸಾಲ ಸೌಲಭ್ಯ',
        'FLEXIBLE_CREDIT': 'ಕಡಿಮೆ ದಾಖಲಾತಿ ಮತ್ತು ವಿಮಾ ಸೌಲಭ್ಯದೊಂದಿಗೆ ಸಾಲ ಸೌಲಭ್ಯ',
        'RECOVERS_FROM_LOSS': 'ಬೆಳೆ ನಷ್ಟದಿಂದ ಚೇತರಿಸಿಕೊಳ್ಳಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ',
        'LOW_INTEREST': 'ಸರ್ಕಾರಿ ಸಹಾಯಧನದೊಂದಿಗೆ ಕಡಿಮೆ ಬಡ್ಡಿ ದರ',
        'SUITABLE_FOR_RECOVERY': 'ಬೆಳೆ ಸುಧಾರಣೆ ಮತ್ತು ಪುನರ್ವಸತಿಗೆ ಸೂಕ್ತವಾಗಿದೆ',
        'MISS_ADVISORY': 'ನೀವು ಅಲ್ಪಾವಧಿ ಬೆಳೆ ಸಾಲ ಅಥವಾ ಕೆಸಿಸಿ ಪಡೆದು ಸಮಯಕ್ಕೆ ಮರುಪಾವತಿಸಿದರೆ ಅನ್ವयಿಸುತ್ತದೆ',
        'AGTL_ADVISORY': 'ಬ್ಯಾಂಕುಗಳ ಮೂಲಕ ಲಭ್ಯವಿದೆ; ಬ್ಯಾಂಕ್ ನೀತಿಗಳ ಮೇಲೆ ಅರ್ಹತೆ ಆಧಾರಿತವಾಗಿದೆ',
        'SYSTEM_DISCLAIMER': 'ಇದು ಕೇವಲ ಸಲಹಾ ವ್ಯವಸ್ಥೆಯಾಗಿದೆ. ಅಂತಿಮ ಅರ್ಹತೆ ಸರ್ಕಾರಿ ಅಧಿಕಾರಿಗಳು ಮತ್ತು ಹಣಕಾಸು ಸಂಸ್ಥೆಗಳ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತದೆ.',
        'SYSTEM_NOTE': 'ಈ ವ್ಯವಸ್ಥೆಯು ಆಧಾರ್, ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ ಅಥವಾ ಬಯೋಮೆಟ್ರಿಕ್ ಡೇಟಾವನ್ನು ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ.',
        'VISIT_OFFICIAL_PORTAL': 'ಸಂಪೂರ್ಣ ವಿವರಗಳಿಗಾಗಿ ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್ ಭೇಟಿ ನೀಡಿ.',
    }
}


def t(key, lang='en', **kwargs):
    translations = _TRANSLATIONS.get(lang) or _TRANSLATIONS.get(lang.split('-')[0]) or _TRANSLATIONS['en']
    value = translations.get(key, key)
    for k, v in kwargs.items():
        value = value.replace('{' + k + '}', str(v))
    return value


# ---------------------------------------------------------------------------
# Scheme matching
# ---------------------------------------------------------------------------
def generate_scheme_eligibility_summary(scheme, farmer_data):
    parts = []
    e = scheme['eligibility']
    if is_universal(e.get('lossTypes')):
        parts.append('all loss types')
    elif isinstance(e.get('lossTypes'), list):
        parts.append(f"{'/ '.join(e['lossTypes'])} losses")
    if is_universal(e.get('states')):
        parts.append('available nationwide')
    else:
        parts.append('available in specific states')
    if is_universal(e.get('landholdingCategories')):
        parts.append('all farmer categories')
    elif isinstance(e.get('landholdingCategories'), list):
        parts.append(f"{'/ '.join(e['landholdingCategories'])} farmers")
    return 'Eligible for: ' + ', '.join(parts)


def evaluate_scheme_eligibility(scheme, farmer_data):
    e = scheme['eligibility']
    lang = farmer_data.get('language', 'en')
    reasons = []
    eligible = True

    # Rule 1: loss type
    if not includes_or_universal(e.get('lossTypes'), farmer_data.get('lossType')):
        eligible = False
    else:
        lt = farmer_data.get('lossType', '')
        if lt:
            reasons.append(t(f'COVERS_{lt.upper()}', lang))

    # Rule 2: severity
    if not includes_or_universal(e.get('lossSeverity'), farmer_data.get('lossSeverity')):
        eligible = False
    else:
        sev = farmer_data.get('lossSeverity', '')
        if sev == 'high':
            reasons.append(t('APPLICABLE_HIGH_SEVERITY', lang))
        elif sev == 'medium':
            reasons.append(t('APPLICABLE_MEDIUM_SEVERITY', lang))
        else:
            reasons.append(t('APPLICABLE_ANY_SEVERITY', lang))

    # Rule 3: state
    if not check_state_match(e.get('states'), farmer_data.get('state')):
        eligible = False
    else:
        if is_universal(e.get('states')):
            reasons.append(t('AVAILABLE_NATIONWIDE', lang))
        else:
            reasons.append(t('AVAILABLE_IN_STATE', lang, state=farmer_data.get('state', '')))

    # Rule 4: landholding
    lh = farmer_data.get('landholdingCategory')
    if lh:
        if not includes_or_universal(e.get('landholdingCategories'), lh):
            eligible = False
        else:
            reasons.append(t(f'SUITABLE_{lh.upper()}', lang))

    # Rule 5: crop type
    if e.get('cropTypes') and not includes_or_universal(e.get('cropTypes'), farmer_data.get('cropType')):
        eligible = False

    # Category reasoning
    if eligible:
        cat = scheme.get('category', '')
        if cat == 'crop_insurance':
            reasons.append(t('PROVIDES_INSURANCE', lang))
        elif cat == 'income_support':
            reasons.append(t('PROVIDES_INCOME_SUPPORT', lang))
        elif cat == 'advisory':
            reasons.append(t('PROVIDES_ADVISORY', lang))
        elif cat == 'state_crop_loss_relief':
            if farmer_data.get('lossSeverity') in ('high', 'medium'):
                reasons.append(t('RECOVERS_FROM_LOSS', lang))

    return {
        'isEligible': eligible,
        'reason': '. '.join(reasons) + '.' if eligible and reasons else 'Not eligible based on current criteria'
    }


def match_schemes(farmer_data):
    recommendations = []
    for scheme in SCHEMES:
        result = evaluate_scheme_eligibility(scheme, farmer_data)
        if result['isEligible']:
            recommendations.append({
                'id': scheme['id'],
                'schemeName': scheme['name'],
                'schemeId': scheme['id'],
                'category': scheme['category'],
                'reason': result['reason'],
                'eligibilitySummary': generate_scheme_eligibility_summary(scheme, farmer_data),
                'benefits': scheme['benefits'],
                'requiredDocuments': scheme['requiredDocuments'],
                'applicationChannel': scheme['applicationChannel'],
                'officialLink': scheme['officialLink'],
                'disclaimer': scheme['disclaimer'],
            })
    return recommendations


# ---------------------------------------------------------------------------
# Loan matching
# ---------------------------------------------------------------------------
def generate_loan_eligibility_summary(loan, farmer_data):
    return (f"Interest rate: {loan.get('interestRate', 'N/A')} | "
            f"Loan amount: {loan.get('loanAmount', 'N/A')} | "
            f"Repayment: {loan.get('repaymentPeriod', 'N/A')}")


def evaluate_loan_eligibility(loan, farmer_data):
    e = loan['eligibility']
    lang = farmer_data.get('language', 'en')
    reasons = []
    eligible = True

    # Rule 1: loss type
    if not includes_or_universal(e.get('lossTypes'), farmer_data.get('lossType')):
        eligible = False
    else:
        lt = farmer_data.get('lossType', '')
        if lt:
            reasons.append(f'Suitable for {lt} recovery')

    # Rule 2: severity
    if not includes_or_universal(e.get('lossSeverity'), farmer_data.get('lossSeverity')):
        eligible = False
    else:
        cat = loan.get('category', '')
        if cat == 'credit_facility':
            reasons.append(t('QUICK_ACCESS', lang))
        elif cat == 'recovery_loan':
            reasons.append(t('SUITABLE_FOR_RECOVERY', lang))
        elif cat == 'interest_subsidy':
            reasons.append(t('LOW_INTEREST', lang))

    # Rule 3: state
    if not check_state_match(e.get('states'), farmer_data.get('state')):
        eligible = False
    else:
        if is_universal(e.get('states')):
            reasons.append(t('AVAILABLE_NATIONWIDE', lang))
        else:
            reasons.append(t('AVAILABLE_IN_STATE', lang, state=farmer_data.get('state', '')))

    # Rule 4: landholding
    lh = farmer_data.get('landholdingCategory')
    if lh:
        if not includes_or_universal(e.get('landholdingCategories'), lh):
            eligible = False
        elif lh in ('small', 'marginal'):
            reasons.append(t('PRIORITY_LENDING', lang))

    # Rule 5: crop type
    if e.get('cropTypes') and not includes_or_universal(e.get('cropTypes'), farmer_data.get('cropType')):
        eligible = False

    # Special loan rules
    if eligible:
        loan_id = loan.get('id', '')
        if loan_id == 'kcc':
            reasons.append(t('FLEXIBLE_CREDIT', lang))
        elif loan_id == 'miss':
            reasons.append(t('MISS_ADVISORY', lang))
        elif loan_id == 'agriculture_term_loan':
            reasons.append(t('AGTL_ADVISORY', lang))

    return {
        'isEligible': eligible,
        'reason': '. '.join(reasons) + '.' if eligible and reasons else 'Not suitable based on current criteria'
    }


def match_loans(farmer_data):
    recommendations = []
    for loan in LOANS:
        result = evaluate_loan_eligibility(loan, farmer_data)
        if result['isEligible']:
            recommendations.append({
                'id': loan['id'],
                'loanName': loan['name'],
                'loanId': loan['id'],
                'category': loan['category'],
                'reason': result['reason'],
                'eligibilitySummary': generate_loan_eligibility_summary(loan, farmer_data),
                'benefits': loan['benefits'],
                'interestRate': loan.get('interestRate', 'N/A'),
                'loanAmount': loan.get('loanAmount', 'N/A'),
                'repaymentPeriod': loan.get('repaymentPeriod', 'N/A'),
                'requiredDocuments': loan['requiredDocuments'],
                'applicationChannel': loan['applicationChannel'],
                'officialLink': loan['officialLink'],
                'disclaimer': loan['disclaimer'],
            })
    return recommendations
