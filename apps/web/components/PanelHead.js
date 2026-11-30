export default function PanelHead({ crumb, title, text }) {
  return (
    <header className="panel-head">
      <p className="crumb">{crumb}</p>
      <h1>{title}</h1>
      {text ? <p>{text}</p> : null}
    </header>
  );
}
