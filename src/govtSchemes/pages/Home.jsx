import { Link } from "react-router-dom";

export default function Home() {
  return (
    <div className="home-actions">
      <Link className="action-card" to="/govtschemes/schemes">
        Government Schemes
        <p>Check subsidies, compensation, and support programs</p>
      </Link>

      <Link className="action-card" to="/govtschemes/loans">
        Agricultural Loans
        <p>Find loans and financial assistance you are eligible for</p>
      </Link>
    </div>
  );
}
