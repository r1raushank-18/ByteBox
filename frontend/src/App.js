import {useEffect,useMemo,useState} from "react";import {BrowserRouter,useNavigate,useParams,Link,Routes,Route} from "react-router-dom";import axios from "axios";import {Search,ShoppingBag,Plus,Minus,ArrowRight,ChefHat,LogOut,RefreshCw,CheckCircle2,Clock3,ShieldCheck,Trash2,Edit3,X,Package,TrendingUp,UtensilsCrossed,Download,Calendar} from "lucide-react";import "@/App.css";
const API=`${process.env.REACT_APP_BACKEND_URL}/api`;const api=axios.create({baseURL:API,withCredentials:true});
const imgFallback="https://images.unsplash.com/photo-1552566626-52f8b828add9?auto=format&fit=crop&w=800&q=80";
const CATEGORIES=["Meals & Combos","Snacks & Fast Food","Healthy Bites","Beverages","Desserts"];
const roleHome=(user)=>user?.role==="admin"?"/owner":"/staff";
const todayISO=()=>new Date().toISOString().slice(0,10);
function Logo({dark=false}){return <Link data-testid="brand-logo" to="/" className={`logo ${dark?"logo-dark":""}`}><span className="logo-mark">B</span><span>BYTE BOX<small>GNIOT CAMPUS CANTEEN</small></span></Link>}
function Shell({children,dark=false}){return <div className={dark?"staff-shell":"app-shell"}>{children}</div>}
function NavigateTo({path}){const nav=useNavigate();useEffect(()=>nav(path,{replace:true}),[nav,path]);return <div className="loading">Redirecting...</div>}

function Menu(){const [items,setItems]=useState([]),[q,setQ]=useState(""),[cat,setCat]=useState("All Items"),[cart,setCart]=useState(()=>JSON.parse(localStorage.getItem("bytebox-cart")||"[]"));const nav=useNavigate();useEffect(()=>{api.get("/menu").then(r=>setItems(r.data)).catch(()=>{});},[]);useEffect(()=>localStorage.setItem("bytebox-cart",JSON.stringify(cart)),[cart]);const cats=["All Items",...CATEGORIES];const filtered=items.filter(x=>(cat==="All Items"||x.category===cat)&&x.name.toLowerCase().includes(q.toLowerCase()));const add=(x)=>setCart(c=>{const found=c.find(y=>y.id===x.id);return found?c.map(y=>y.id===x.id?{...y,quantity:y.quantity+1}:y):[...c,{...x,quantity:1}]});return <Shell><header className="topbar"><Logo/><nav><Link data-testid="nav-about" to="/about">About</Link><Link data-testid="nav-staff" to="/staff/login">Staff portal <ShieldCheck size={14}/></Link><button data-testid="cart-button" className="cart-btn" onClick={()=>nav("/checkout")}><ShoppingBag size={17}/> Cart <b>{cart.reduce((a,x)=>a+x.quantity,0)}</b></button></nav></header><main className="menu-main"><section className="menu-intro"><div><p className="eyebrow">TODAY AT THE CAMPUS COUNTER</p><h1>Good food.<br/><em>Zero waiting.</em></h1><p className="intro-copy">Order ahead from the GNIOT canteen and get your token before you reach the counter.</p><span data-testid="veg-only-label" className="veg-only-label">✦ 100% PURE VEG MENU</span></div><div className="intro-art"><img data-testid="menu-hero-image" src="https://images.unsplash.com/photo-1590742309630-e9f9b66da3f7?crop=entropy&cs=srgb&fm=jpg&q=85" onError={e=>e.currentTarget.src=imgFallback}/><span>GRAB A BITE,<br/><strong>GET YOUR TOKEN.</strong></span></div></section><div className="menu-tools"><div className="search-box"><Search size={18}/><input data-testid="menu-search-input" aria-label="Search menu" value={q} onChange={e=>setQ(e.target.value)} placeholder="Search the veg menu..."/></div><div className="filter-row"><div className="chips">{cats.map(x=><button data-testid={`category-${x.toLowerCase().replaceAll(" ","-")}`} className={cat===x?"chip active":"chip"} onClick={()=>setCat(x)} key={x}>{x}</button>)}</div><span data-testid="veg-filter-fixed" className="fixed-veg-filter">✦ Veg only</span></div></div><div className="section-heading"><div><p className="eyebrow">FRESH FROM THE KITCHEN</p><h2>Pick your favourites</h2></div><span data-testid="menu-count">{filtered.length} items</span></div><div className="product-grid">{filtered.map(x=><article data-testid={`menu-item-${x.id}`} className="product" key={x.id}><div className="product-image"><img src={x.image_url} onError={e=>e.currentTarget.src=imgFallback}/><span className="veg">✦ VEG</span></div><div className="product-info"><p className="product-category">{x.category}</p><h3>{x.name}</h3><p>{x.description}</p><div className="product-bottom"><strong>₹{x.price}</strong><button data-testid={`add-to-cart-${x.id}`} disabled={!x.is_available} onClick={()=>add(x)}>{x.is_available?<><Plus size={16}/> Add</>:"Sold out"}</button></div></div></article>)}</div></main></Shell>}

function Checkout(){const [cart,setCart]=useState(()=>JSON.parse(localStorage.getItem("bytebox-cart")||"[]")),[form,setForm]=useState({customer_name:"",customer_reference:""}),[loading,setLoading]=useState(false),[err,setErr]=useState("");const nav=useNavigate();const total=cart.reduce((a,x)=>a+x.price*x.quantity,0);const update=(id,d)=>setCart(c=>c.map(x=>x.id===id?{...x,quantity:Math.max(0,x.quantity+d)}:x).filter(x=>x.quantity));const place=async e=>{e.preventDefault();setLoading(true);try{const r=await api.post("/orders",{...form,payment_method:"Cash at Counter",items:cart.map(x=>({menu_item_id:x.id,quantity:x.quantity}))});localStorage.removeItem("bytebox-cart");nav(`/order/${r.data.id}`)}catch(e){setErr(e.response?.data?.detail||"Could not place order") }finally{setLoading(false)}};return <Shell><header className="topbar"><Logo/><Link data-testid="back-menu-link" to="/">← Back to menu</Link></header><main className="checkout-page"><div><p className="eyebrow">CHECKOUT</p><h1>Your order,<br/><em>your token.</em></h1><p className="muted">Pay at the counter when you collect your food.</p></div><div className="checkout-layout"><section className="order-lines"><h2>Order summary <span>{cart.reduce((a,x)=>a+x.quantity,0)} items</span></h2>{!cart.length?<div data-testid="empty-cart" className="empty"><ShoppingBag size={30}/><h3>Your cart is empty</h3><Link data-testid="empty-cart-menu-link" to="/">Browse the menu <ArrowRight size={16}/></Link></div>:cart.map(x=><div data-testid={`cart-item-${x.id}`} className="cart-line" key={x.id}><img src={x.image_url}/><div><b>{x.name}</b><small>₹{x.price} each</small></div><div className="qty"><button data-testid={`decrease-${x.id}`} onClick={()=>update(x.id,-1)}><Minus size={14}/></button><span>{x.quantity}</span><button data-testid={`increase-${x.id}`} onClick={()=>update(x.id,1)}><Plus size={14}/></button></div><strong>₹{x.price*x.quantity}</strong></div>)}</section><form data-testid="checkout-form" onSubmit={place} className="checkout-form"><h2>Almost there</h2><label>Your name<input data-testid="customer-name-input" required value={form.customer_name} onChange={e=>setForm({...form,customer_name:e.target.value})} placeholder="e.g. Aarav Sharma"/></label><label>Student ID or phone <span>optional</span><input data-testid="customer-reference-input" value={form.customer_reference} onChange={e=>setForm({...form,customer_reference:e.target.value})} placeholder="For easy order lookup"/></label><div className="payment-choice"><span>Payment method</span><b>Cash at Counter</b><small>UPI payments coming soon</small></div><div className="totals"><span>Subtotal</span><strong>₹{total}</strong><span>Campus service fee</span><strong>₹0</strong><hr/><b>Total</b><b className="total">₹{total}</b></div>{err&&<div data-testid="checkout-error" className="error">{err}</div>}<button data-testid="place-order-button" className="primary wide" disabled={!cart.length||loading}>{loading?"Creating your token...":<>Place order <ArrowRight size={17}/></>}</button></form></div></main></Shell>}

function OrderTrack(){const {id}=useParams();const [order,setOrder]=useState(null);useEffect(()=>{const load=()=>api.get(`/orders/${id}`).then(r=>setOrder(r.data));load();const t=setInterval(load,5000);return()=>clearInterval(t)},[id]);if(!order)return <div className="loading">Loading your token...</div>;const steps=["Preparing","Ready for Pickup","Completed"];return <Shell><header className="topbar"><Logo/><Link data-testid="track-menu-link" to="/">Order another</Link></header><main className="track-page"><div className="ticket"><p className="eyebrow">YOUR BYTE BOX TOKEN</p><div data-testid="order-token" className="token">{order.token_number}</div><h1>{order.status==="Ready for Pickup"?"Your order is ready!":"We’re on it."}</h1><p data-testid="order-status" className="track-status"><Clock3 size={17}/> {order.status}</p><div className="progress">{steps.map((s,i)=><div className={steps.indexOf(order.status)>=i?"step done":"step"} key={s}><span>{steps.indexOf(order.status)>=i?<CheckCircle2 size={18}/>:i+1}</span><small>{s}</small></div>)}</div><div className="track-items">{order.items.map(x=><div data-testid={`tracked-item-${x.menu_item_id}`} key={x.menu_item_id}><span>{x.quantity} × {x.item_name_snapshot}</span><b>₹{x.line_total}</b></div>)}</div><div className="track-total"><span>Total · Cash at Counter</span><strong>₹{order.total_amount}</strong></div><Link data-testid="track-back-menu" className="primary wide link-btn" to="/">Back to menu <ArrowRight size={17}/></Link></div></main></Shell>}

function Login({onLogin,kind="staff"}){
  const [form,setForm]=useState({email:"",password:""}),[err,setErr]=useState(""),[loading,setLoading]=useState(false);
  const nav=useNavigate();
  const isOwner=kind==="owner";
  const submit=async e=>{
    e.preventDefault();setErr("");setLoading(true);
    try{
      const r=await api.post("/auth/login",form);
      if(isOwner && r.data.role!=="admin"){
        await api.post("/auth/logout");
        setErr("These credentials are not for the owner portal.");
        setLoading(false);return;
      }
      onLogin(r.data);
      nav(roleHome(r.data),{replace:true});
    }catch(e){
      setErr(e.response?.data?.detail||"Login failed");
    }finally{setLoading(false)}
  };
  return <Shell dark><div className="login-wrap"><Logo dark/><form data-testid={isOwner?"owner-login-form":"staff-login-form"} className="login-card" onSubmit={submit}>
    <p className={`eyebrow ${isOwner?"orange":"amber"}`}>{isOwner?"OWNER ACCESS":"STAFF ACCESS"}</p>
    <h1>{isOwner?"Welcome, owner.":"Welcome back."}</h1>
    <p className="muted">{isOwner?"Sign in to review sales and manage the menu.":"Sign in to manage the live token board."}</p>
    <label>{isOwner?"Owner ID":"Staff ID"}<input data-testid={isOwner?"owner-id-input":"staff-email-input"} type="text" autoComplete="username" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label>
    <label>Password<input data-testid={isOwner?"owner-password-input":"staff-password-input"} type="password" autoComplete="current-password" required value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label>
    {err&&<div data-testid="login-error" className="error">{err}</div>}
    <button data-testid={isOwner?"owner-login-button":"staff-login-button"} className="primary wide" disabled={loading}>{loading?"Signing in...":<>{isOwner?"Enter owner portal":"Enter staff portal"} <ArrowRight size={17}/></>}</button>
    <div className="login-foot">
      <Link data-testid="login-home-link" to="/">← Back to customer menu</Link>
      <Link data-testid={isOwner?"to-staff-login":"to-owner-login"} to={isOwner?"/staff/login":"/owner/login"}>{isOwner?"Staff portal →":"Owner portal →"}</Link>
    </div>
  </form></div></Shell>
}

function Staff({user,setUser}){
  const [orders,setOrders]=useState([]);
  const nav=useNavigate();
  const load=()=>api.get("/staff/orders").then(r=>setOrders(r.data)).catch(()=>{});
  useEffect(()=>{load();const t=setInterval(load,5000);return()=>clearInterval(t)},[]);
  const move=async(o,status)=>{try{await api.patch(`/staff/orders/${o.id}`,{status});load()}catch(e){}};
  const logout=async()=>{await api.post("/auth/logout");setUser(null);nav("/")};
  return <Shell dark>
    <header className="staff-top"><Logo dark/><div>
      <span data-testid="staff-user">{user?.name}</span>
      {user?.role==="admin"&&<Link data-testid="staff-to-owner" className="ghost-btn" to="/owner">Owner portal <ArrowRight size={14}/></Link>}
      <button data-testid="staff-refresh" onClick={load}><RefreshCw size={16}/> Refresh</button>
      <button data-testid="staff-logout" onClick={logout}><LogOut size={16}/></button>
    </div></header>
    <main className="board"><div className="board-heading"><div><p className="eyebrow amber">LIVE COUNTER BOARD</p><h1>Service, at a glance.</h1></div><span data-testid="board-updated"><span className="live-dot"/> Updating every 5 seconds</span></div>
    <div className="board-columns">
      <section className="board-column preparing"><h2><span>Preparing</span><b data-testid="preparing-count">{orders.filter(x=>x.status==="Preparing").length}</b></h2>
        {orders.filter(x=>x.status==="Preparing").map(o=><OrderCard key={o.id} order={o} action={()=>move(o,"Ready for Pickup")} label="Mark ready"/>)}
        {!orders.some(x=>x.status==="Preparing")&&<div data-testid="empty-preparing" className="board-empty"><ChefHat size={28}/><span>Kitchen is clear</span></div>}
      </section>
      <section className="board-column ready"><h2><span>Ready for Pickup</span><b data-testid="ready-count">{orders.filter(x=>x.status==="Ready for Pickup").length}</b></h2>
        {orders.filter(x=>x.status==="Ready for Pickup").map(o=><OrderCard key={o.id} order={o} action={()=>move(o,"Completed")} label="Complete order"/>)}
        {!orders.some(x=>x.status==="Ready for Pickup")&&<div data-testid="empty-ready" className="board-empty"><CheckCircle2 size={28}/><span>No tokens waiting</span></div>}
      </section>
    </div></main>
  </Shell>
}

function OrderCard({order,action,label}){return <article data-testid={`staff-order-${order.id}`} className="board-card"><div className="board-card-top"><strong>{order.token_number}</strong><span>{new Date(order.created_at).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})}</span></div>{order.items.map(x=><div className="board-item" key={x.menu_item_id}><span>{x.quantity} × {x.item_name_snapshot}</span><b>₹{x.line_total}</b></div>)}<div className="board-card-bottom"><span>{order.customer_name}</span><button data-testid={`advance-order-${order.id}`} onClick={action}>{label} <ArrowRight size={14}/></button></div></article>}

const emptyMenuForm={name:"",description:"",category:"Snacks & Fast Food",price:50,image_url:imgFallback,food_type:"Veg",is_available:true};
function Owner({user,setUser}){
  const [tab,setTab]=useState("sales");
  const [stats,setStats]=useState(null);
  const [orders,setOrders]=useState([]);
  const [items,setItems]=useState([]);
  const [form,setForm]=useState(emptyMenuForm);
  const [editing,setEditing]=useState(null);
  const [filter,setFilter]=useState("All");
  const [query,setQuery]=useState("");
  const [date,setDate]=useState(todayISO());
  const [busy,setBusy]=useState(false);
  const [editImgOk,setEditImgOk]=useState(true);
  const [formImgOk,setFormImgOk]=useState(true);
  const nav=useNavigate();
  const loadOrders=(d=date)=>api.get(`/admin/orders?date=${encodeURIComponent(d)}`).then(r=>setOrders(r.data)).catch(()=>{});
  const loadRest=()=>Promise.all([api.get("/admin/summary"),api.get("/admin/menu")]).then(([a,c])=>{setStats(a.data);setItems(c.data)}).catch(()=>{});
  useEffect(()=>{loadRest();loadOrders(date);const t=setInterval(()=>{loadRest();loadOrders(date)},10000);return()=>clearInterval(t)},[date]);
  const logout=async()=>{await api.post("/auth/logout");setUser(null);nav("/")};
  const toggle=async x=>{await api.put(`/admin/menu/${x.id}`,{...x,is_available:!x.is_available});loadRest()};
  const del=async x=>{if(!window.confirm(`Delete "${x.name}" from the menu?`))return;await api.delete(`/admin/menu/${x.id}`);loadRest()};
  const addItem=async e=>{e.preventDefault();setBusy(true);try{await api.post("/admin/menu",{...form,price:Number(form.price),image_url:(form.image_url||imgFallback).trim()});setForm(emptyMenuForm);setFormImgOk(true);loadRest()}finally{setBusy(false)}};
  const openEdit=(x)=>{setEditing({...x});setEditImgOk(true)};
  const saveEdit=async e=>{e.preventDefault();setBusy(true);try{await api.put(`/admin/menu/${editing.id}`,{...editing,price:Number(editing.price),image_url:(editing.image_url||imgFallback).trim()});setEditing(null);loadRest()}finally{setBusy(false)}};
  const download=()=>{const url=`${API}/admin/orders/export?date=${encodeURIComponent(date)}`;const a=document.createElement("a");a.href=url;a.download=`bytebox-orders-${date}.csv`;document.body.appendChild(a);a.click();a.remove()};
  const popular=useMemo(()=>{const m=new Map();orders.forEach(o=>(o.items||[]).forEach(it=>m.set(it.item_name_snapshot,(m.get(it.item_name_snapshot)||0)+it.quantity)));return [...m.entries()].sort((a,b)=>b[1]-a[1]).slice(0,5)},[orders]);
  const filteredOrders=orders.filter(o=>(filter==="All"||o.status===filter)&&(!query||o.token_number.toLowerCase().includes(query.toLowerCase())||(o.customer_name||"").toLowerCase().includes(query.toLowerCase())));
  const metrics=[["Orders today",stats?.total_orders||0,"Placed today"],["Active",stats?.active_orders||0,"Preparing + ready"],["Completed",stats?.completed_orders||0,"Served today"],["Today's value",`₹${stats?.order_value||0}`,"Cash at counter"]];
  const isToday=date===todayISO();
  return <Shell>
    <header className="topbar"><Logo/><div className="admin-actions">
      <span data-testid="owner-user">{user?.name}</span>
      <Link data-testid="owner-to-board" className="ghost-btn-light" to="/staff">Live board <ArrowRight size={14}/></Link>
      <button data-testid="owner-logout" onClick={logout}><LogOut size={16}/> Sign out</button>
    </div></header>
    <main className="admin-page">
      <div className="admin-heading"><div><p className="eyebrow">OWNER CONTROL ROOM</p><h1>Hello, {user?.name?.split("BYTE BOX ")[1]||"Owner"}.</h1><p className="muted" style={{maxWidth:560,marginTop:8}}>Review sales, keep the menu fresh, and jump into the live board when the kitchen is busy.</p></div></div>
      <div className="metric-grid">{metrics.map(x=><div data-testid={`metric-${x[0].toLowerCase().replaceAll(" ","-").replaceAll("'","")}`} className="metric" key={x[0]}><span>{x[0]}</span><strong>{x[1]}</strong><small>{x[2]}</small></div>)}</div>

      <div className="owner-tabs" role="tablist">
        <button data-testid="tab-sales" role="tab" aria-selected={tab==="sales"} className={tab==="sales"?"owner-tab active":"owner-tab"} onClick={()=>setTab("sales")}><TrendingUp size={15}/> Sales history</button>
        <button data-testid="tab-menu" role="tab" aria-selected={tab==="menu"} className={tab==="menu"?"owner-tab active":"owner-tab"} onClick={()=>setTab("menu")}><UtensilsCrossed size={15}/> Menu management</button>
      </div>

      {tab==="sales"&&<section className="owner-panel">
        <div className="section-heading"><div><p className="eyebrow">RECENT ACTIVITY</p><h2>{isToday?"Today's orders":`Orders on ${date}`}</h2></div><span data-testid="sales-count">{filteredOrders.length} orders</span></div>
        <div className="sales-tools">
          <div className="search-box"><Search size={16}/><input data-testid="sales-search" placeholder="Search by token or customer..." value={query} onChange={e=>setQuery(e.target.value)}/></div>
          <div className="sales-date-tools">
            <label className="date-picker" title="Pick a day"><Calendar size={14}/><input data-testid="sales-date" type="date" value={date} max={todayISO()} onChange={e=>setDate(e.target.value||todayISO())}/></label>
            {!isToday&&<button data-testid="sales-today" className="chip" onClick={()=>setDate(todayISO())}>Jump to today</button>}
            <button data-testid="sales-download" className="chip download-btn" onClick={download}><Download size={14}/> Download CSV</button>
          </div>
        </div>
        <div className="chips sales-status-filters">{["All","Preparing","Ready for Pickup","Completed","Cancelled"].map(x=><button data-testid={`filter-${x.toLowerCase().replaceAll(" ","-")}`} className={filter===x?"chip active":"chip"} onClick={()=>setFilter(x)} key={x}>{x}</button>)}</div>
        <div className="sales-table" data-testid="sales-table">
          <div className="sales-row sales-head"><span>Token</span><span>Customer</span><span>Items</span><span>Total</span><span>Status</span><span>Placed</span></div>
          {!filteredOrders.length&&<div className="empty" data-testid="empty-sales"><Package size={30}/><h3>No orders for this day</h3><p className="muted">Pick another date or wait for a student to place one.</p></div>}
          {filteredOrders.map(o=><div data-testid={`sales-row-${o.id}`} className="sales-row" key={o.id}>
            <b>{o.token_number}</b>
            <span>{o.customer_name}{o.customer_reference?<small> · {o.customer_reference}</small>:null}</span>
            <span className="sales-items">{(o.items||[]).map(x=>`${x.quantity}× ${x.item_name_snapshot}`).join(", ")}</span>
            <strong>₹{o.total_amount}</strong>
            <span className={`status-pill ${o.status==="Completed"?"live":o.status==="Cancelled"?"off":"pending"}`}>{o.status}</span>
            <small>{new Date(o.created_at).toLocaleString([],{dateStyle:"short",timeStyle:"short"})}</small>
          </div>)}
        </div>
        {popular.length>0&&<div className="popular-block"><p className="eyebrow">BESTSELLERS {isToday?"TODAY":`ON ${date}`}</p>
          <div className="popular-grid">{popular.map(([n,c])=><div data-testid={`popular-${n.toLowerCase().replaceAll(" ","-")}`} key={n} className="popular-item"><b>{n}</b><span>{c} served</span></div>)}</div>
        </div>}
      </section>}

      {tab==="menu"&&<section className="owner-panel">
        <div className="section-heading"><div><p className="eyebrow">MENU MANAGEMENT</p><h2>Add, edit, or pause items</h2></div><span data-testid="menu-items-count">{items.length} items</span></div>
        <div className="manage-layout">
          <form data-testid="add-menu-form" className="checkout-form" onSubmit={addItem}>
            <h2>New menu item</h2>
            <label>Name<input data-testid="menu-name-input" required value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="e.g. Veg Momos"/></label>
            <label>Description<input data-testid="menu-description-input" value={form.description} onChange={e=>setForm({...form,description:e.target.value})} placeholder="Short description"/></label>
            <label>Price (₹)<input data-testid="menu-price-input" type="number" min="1" step="1" required value={form.price} onChange={e=>setForm({...form,price:e.target.value})}/></label>
            <label>Image URL<input data-testid="menu-image_url-input" value={form.image_url} onChange={e=>{setForm({...form,image_url:e.target.value});setFormImgOk(true)}} placeholder="https://..."/></label>
            <div className="img-preview" data-testid="add-image-preview"><img src={form.image_url||imgFallback} alt="preview" onLoad={()=>setFormImgOk(true)} onError={()=>setFormImgOk(false)}/>{!formImgOk&&<small className="img-warn">This image URL failed to load — the fallback will be used.</small>}</div>
            <label>Category<select data-testid="menu-category-input" value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label>
            <button data-testid="save-menu-button" className="primary wide" disabled={busy}>{busy?"Saving...":<>Save item <Plus size={17}/></>}</button>
          </form>
          <div className="admin-table">{items.map(x=><div data-testid={`owner-menu-row-${x.id}`} className="admin-row owner-row" key={x.id}>
            <img key={x.image_url} src={x.image_url} alt={x.name} onError={e=>{e.currentTarget.onerror=null;e.currentTarget.src=imgFallback}}/>
            <div><b>{x.name}</b><small>{x.category} · ₹{x.price}</small></div>
            <span className={x.is_available?"status-pill live":"status-pill off"}>{x.is_available?"Available":"Off"}</span>
            <div className="row-actions">
              <button data-testid={`toggle-menu-${x.id}`} title={x.is_available?"Mark unavailable":"Mark available"} onClick={()=>toggle(x)}>{x.is_available?"Disable":"Enable"}</button>
              <button data-testid={`edit-menu-${x.id}`} title="Edit item" onClick={()=>openEdit(x)}><Edit3 size={14}/></button>
              <button data-testid={`delete-menu-${x.id}`} title="Delete item" className="danger" onClick={()=>del(x)}><Trash2 size={14}/></button>
            </div>
          </div>)}</div>
        </div>
      </section>}

      {editing&&<div className="modal-backdrop" onClick={()=>setEditing(null)}>
        <form data-testid="edit-menu-form" className="modal checkout-form" onClick={e=>e.stopPropagation()} onSubmit={saveEdit}>
          <div className="modal-head"><h2>Edit menu item</h2><button data-testid="close-edit" type="button" className="icon-btn" onClick={()=>setEditing(null)}><X size={16}/></button></div>
          <label>Name<input data-testid="edit-name-input" required value={editing.name} onChange={e=>setEditing({...editing,name:e.target.value})}/></label>
          <label>Description<input data-testid="edit-description-input" value={editing.description||""} onChange={e=>setEditing({...editing,description:e.target.value})}/></label>
          <label>Price (₹)<input data-testid="edit-price-input" type="number" min="1" step="1" required value={editing.price} onChange={e=>setEditing({...editing,price:e.target.value})}/></label>
          <label>Image URL<input data-testid="edit-image-input" value={editing.image_url||""} onChange={e=>{setEditing({...editing,image_url:e.target.value});setEditImgOk(true)}} placeholder="https://..."/></label>
          <div className="img-preview" data-testid="edit-image-preview"><img key={editing.image_url} src={editing.image_url||imgFallback} alt="preview" onLoad={()=>setEditImgOk(true)} onError={()=>setEditImgOk(false)}/>{!editImgOk&&<small className="img-warn">This image URL failed to load — the fallback will be used.</small>}</div>
          <label>Category<select data-testid="edit-category-input" value={editing.category} onChange={e=>setEditing({...editing,category:e.target.value})}>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label>
          <label className="row-check"><input data-testid="edit-available-input" type="checkbox" checked={!!editing.is_available} onChange={e=>setEditing({...editing,is_available:e.target.checked})}/> Available on menu</label>
          <button data-testid="save-edit-button" className="primary wide" disabled={busy}>{busy?"Saving...":<>Save changes <CheckCircle2 size={16}/></>}</button>
        </form>
      </div>}
    </main>
  </Shell>
}

function About(){return <Shell><header className="topbar"><Logo/><Link data-testid="about-back-link" to="/">← Back to menu</Link></header><main className="about-page"><p className="eyebrow">INNOVATION & DESIGN THINKING LAB · AID 151</p><h1>BYTE BOX is how campus food<br/><em>keeps moving.</em></h1><p className="about-lead">A smart canteen token system designed for the GNIOT campus — less queue, clearer orders, and a better break between classes.</p><div className="about-grid"><div><span className="about-number">01</span><h2>Order ahead</h2><p>Browse a real-time menu, build your basket, and place a cash-at-counter order in seconds.</p></div><div><span className="about-number">02</span><h2>Get your token</h2><p>A unique token keeps every order easy to identify from kitchen to pickup.</p></div><div><span className="about-number">03</span><h2>Move with clarity</h2><p>Staff see Preparing and Ready for Pickup in one focused live board.</p></div></div></main></Shell>}

function RequireAuth({user,role,children}){
  if(!user) return <NavigateTo path="/staff/login"/>;
  if(role==="admin" && user.role!=="admin") return <NavigateTo path="/staff"/>;
  return children;
}

function App(){
  const [user,setUser]=useState(undefined);
  useEffect(()=>{api.get("/auth/me").then(r=>setUser(r.data)).catch(()=>setUser(null))},[]);
  if(user===undefined) return <div className="loading">Opening BYTE BOX...</div>;
  return <BrowserRouter><Routes>
    <Route path="/" element={<Menu/>}/>
    <Route path="/checkout" element={<Checkout/>}/>
    <Route path="/order/:id" element={<OrderTrack/>}/>
    <Route path="/about" element={<About/>}/>
    <Route path="/staff/login" element={user?<NavigateTo path={roleHome(user)}/>:<Login kind="staff" onLogin={setUser}/>}/>
    <Route path="/owner/login" element={user?<NavigateTo path={roleHome(user)}/>:<Login kind="owner" onLogin={setUser}/>}/>
    <Route path="/staff" element={<RequireAuth user={user}><Staff user={user} setUser={setUser}/></RequireAuth>}/>
    <Route path="/owner" element={<RequireAuth user={user} role="admin"><Owner user={user} setUser={setUser}/></RequireAuth>}/>
    <Route path="/admin" element={<NavigateTo path="/owner"/>}/>
    <Route path="/admin/menu" element={<NavigateTo path="/owner"/>}/>
    <Route path="*" element={<NavigateTo path="/"/>}/>
  </Routes></BrowserRouter>
}
export default App;
