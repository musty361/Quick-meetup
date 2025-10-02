import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import { Button } from './components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Badge } from './components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogDescription } from './components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Toaster } from './components/ui/sonner';
import { toast } from 'sonner';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem('token'));

  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUser();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchUser = async () => {
    try {
      const response = await axios.get(`${API}/auth/me`);
      setUser(response.data);
    } catch (error) {
      console.error('Error fetching user:', error);
      logout();
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password) => {
    try {
      const response = await axios.post(`${API}/auth/login`, { email, password });
      const { access_token, user: userData } = response.data;
      setToken(access_token);
      setUser(userData);
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      return true;
    } catch (error) {
      console.error('Login error:', error);
      return false;
    }
  };

  const register = async (email, username, password) => {
    try {
      await axios.post(`${API}/auth/register`, { email, username, password });
      return await login(email, password);
    } catch (error) {
      console.error('Registration error:', error);
      return false;
    }
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

// Cart Context
const CartContext = createContext();

const useCart = () => {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within a CartProvider');
  }
  return context;
};

const CartProvider = ({ children }) => {
  const { user } = useAuth();
  const [cartItems, setCartItems] = useState([]);

  const fetchCartItems = async () => {
    if (!user) {
      setCartItems([]);
      return;
    }
    try {
      const response = await axios.get(`${API}/cart`);
      setCartItems(response.data);
    } catch (error) {
      console.error('Error fetching cart:', error);
    }
  };

  useEffect(() => {
    fetchCartItems();
  }, [user]);

  return (
    <CartContext.Provider value={{ cartItems, fetchCartItems }}>
      {children}
    </CartContext.Provider>
  );
};

// Components
const Header = () => {
  const { user, logout } = useAuth();
  const { cartItems, fetchCartItems } = useCart();
  const [showAuth, setShowAuth] = useState(false);

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/60">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <h1 className="text-2xl font-bold bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent" data-testid="header-logo">
              QuickMeetups
            </h1>
            <Badge variant="outline" className="text-emerald-600 border-emerald-200">Pro Marketplace</Badge>
          </div>
          
          <div className="flex items-center space-x-4">
            {user ? (
              <>
                <CartButton items={cartItems} onUpdate={fetchCartItems} />
                <div className="flex items-center space-x-2">
                  <span className="text-sm text-gray-600" data-testid="user-welcome">
                    Welcome, {user.username}
                  </span>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={logout}
                    data-testid="logout-btn"
                  >
                    Logout
                  </Button>
                </div>
              </>
            ) : (
              <Dialog open={showAuth} onOpenChange={setShowAuth}>
                <DialogTrigger asChild>
                  <Button data-testid="login-btn">Login / Register</Button>
                </DialogTrigger>
                <DialogContent>
                  <AuthModal onClose={() => setShowAuth(false)} />
                </DialogContent>
              </Dialog>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};

const AuthModal = ({ onClose }) => {
  const { login, register } = useAuth();
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({ email: '', username: '', password: '' });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    const success = isLogin 
      ? await login(formData.email, formData.password)
      : await register(formData.email, formData.username, formData.password);
    
    if (success) {
      toast.success(isLogin ? 'Logged in successfully!' : 'Registered successfully!');
      onClose();
    } else {
      toast.error(isLogin ? 'Login failed. Please check your credentials.' : 'Registration failed. Please try again.');
    }
    
    setLoading(false);
  };

  return (
    <div className="p-6">
      <DialogHeader>
        <DialogTitle data-testid="auth-modal-title">
          {isLogin ? 'Login to Your Account' : 'Create New Account'}
        </DialogTitle>
        <DialogDescription>
          {isLogin ? 'Enter your credentials to access your account' : 'Fill in the details below to create a new account'}
        </DialogDescription>
      </DialogHeader>
      
      <form onSubmit={handleSubmit} className="space-y-4 mt-4" data-testid="auth-form">
        <div>
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({...formData, email: e.target.value})}
            required
            data-testid="email-input"
          />
        </div>
        
        {!isLogin && (
          <div>
            <Label htmlFor="username">Username</Label>
            <Input
              id="username"
              value={formData.username}
              onChange={(e) => setFormData({...formData, username: e.target.value})}
              required
              data-testid="username-input"
            />
          </div>
        )}
        
        <div>
          <Label htmlFor="password">Password</Label>
          <Input
            id="password"
            type="password"
            value={formData.password}
            onChange={(e) => setFormData({...formData, password: e.target.value})}
            required
            data-testid="password-input"
          />
        </div>
        
        <Button type="submit" className="w-full" disabled={loading} data-testid="auth-submit-btn">
          {loading ? 'Processing...' : (isLogin ? 'Login' : 'Register')}
        </Button>
        
        <Button
          type="button"
          variant="ghost"
          className="w-full"
          onClick={() => setIsLogin(!isLogin)}
          data-testid="auth-toggle-btn"
        >
          {isLogin ? "Don't have an account? Register" : "Already have an account? Login"}
        </Button>
      </form>
    </div>
  );
};

const CartButton = ({ items, onUpdate }) => {
  const [showCart, setShowCart] = useState(false);
  const totalItems = items.reduce((sum, item) => sum + item.quantity, 0);
  const totalAmount = items.reduce((sum, item) => {
    const price = item.item_details?.price || 0;
    return sum + (price * item.quantity);
  }, 0);

  const removeFromCart = async (itemId) => {
    try {
      await axios.delete(`${API}/cart/${itemId}`);
      toast.success('Item removed from cart');
      onUpdate();
    } catch (error) {
      console.error('Error removing item:', error);
      toast.error('Failed to remove item');
    }
  };

  const handleCheckout = async () => {
    const currentUrl = window.location.origin;
    const successUrl = `${currentUrl}/success`;
    const cancelUrl = currentUrl;
    
    try {
      const response = await axios.post(`${API}/checkout/session`, {
        cart_items: items.map(item => item.id),
        success_url: successUrl,
        cancel_url: cancelUrl
      });
      
      window.location.href = response.data.url;
    } catch (error) {
      console.error('Checkout error:', error);
      toast.error('Checkout failed. Please try again.');
    }
  };

  return (
    <Dialog open={showCart} onOpenChange={setShowCart}>
      <DialogTrigger asChild>
        <Button variant="outline" className="relative" data-testid="cart-btn">
          🛒 Cart
          {totalItems > 0 && (
            <Badge className="absolute -top-2 -right-2 bg-emerald-500" data-testid="cart-count">
              {totalItems}
            </Badge>
          )}
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-md" data-testid="cart-modal">
        <DialogHeader>
          <DialogTitle>Shopping Cart ({totalItems} items)</DialogTitle>
          <DialogDescription>
            Review your selected items and proceed to checkout
          </DialogDescription>
        </DialogHeader>
        
        <div className="max-h-96 overflow-y-auto space-y-3">
          {items.length === 0 ? (
            <p className="text-center text-gray-500 py-8" data-testid="empty-cart-msg">Your cart is empty</p>
          ) : (
            items.map(item => (
              <div key={item.id} className="flex items-center justify-between p-3 border rounded" data-testid={`cart-item-${item.id}`}>
                <div className="flex-1">
                  <h4 className="font-medium">{item.item_details?.name || 'Unknown Item'}</h4>
                  <p className="text-sm text-gray-600">
                    ${item.item_details?.price || 0} x {item.quantity}
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => removeFromCart(item.id)}
                  data-testid={`remove-item-${item.id}`}
                >
                  ✕
                </Button>
              </div>
            ))
          )}
        </div>
        
        {items.length > 0 && (
          <div className="space-y-3 pt-3 border-t">
            <div className="flex justify-between font-semibold" data-testid="cart-total">
              <span>Total: ${totalAmount.toFixed(2)}</span>
            </div>
            <Button 
              onClick={handleCheckout} 
              className="w-full bg-emerald-600 hover:bg-emerald-700"
              data-testid="checkout-btn"
            >
              Proceed to Checkout
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

const DemoPaymentInstructions = () => {
  const [showDemo, setShowDemo] = useState(false);
  
  return (
    <Dialog open={showDemo} onOpenChange={setShowDemo}>
      <DialogTrigger asChild>
        <Button variant="outline" className="bg-yellow-50 border-yellow-200 text-yellow-800 hover:bg-yellow-100" data-testid="demo-payment-btn">
          💳 Demo Payment Info
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-md" data-testid="demo-payment-modal">
        <DialogHeader>
          <DialogTitle>🧪 Demo Payment Instructions</DialogTitle>
          <DialogDescription>
            Use these test card numbers for demonstration
          </DialogDescription>
        </DialogHeader>
        
        <div className="space-y-4">
          <div className="bg-green-50 p-4 rounded-lg">
            <h3 className="font-semibold text-green-800 mb-2">✅ Successful Payment</h3>
            <div className="space-y-1 text-sm">
              <p><strong>Card:</strong> 4242 4242 4242 4242</p>
              <p><strong>Expiry:</strong> Any future date (e.g., 12/30)</p>
              <p><strong>CVC:</strong> Any 3 digits (e.g., 123)</p>
              <p><strong>ZIP:</strong> Any 5 digits (e.g., 12345)</p>
            </div>
          </div>
          
          <div className="bg-red-50 p-4 rounded-lg">
            <h3 className="font-semibold text-red-800 mb-2">❌ Failed Payment</h3>
            <div className="space-y-1 text-sm">
              <p><strong>Card:</strong> 4000 0000 0000 0002</p>
              <p><strong>Expiry:</strong> Any future date</p>
              <p><strong>CVC:</strong> Any 3 digits</p>
            </div>
          </div>
          
          <div className="bg-blue-50 p-4 rounded-lg">
            <h3 className="font-semibold text-blue-800 mb-2">💡 Other Test Cards</h3>
            <div className="space-y-1 text-sm">
              <p><strong>Visa:</strong> 4000 0000 0000 0077</p>
              <p><strong>Mastercard:</strong> 5555 5555 5555 4444</p>
              <p><strong>American Express:</strong> 3782 8224 6310 005</p>
            </div>
          </div>
          
          <div className="bg-gray-50 p-4 rounded-lg">
            <p className="text-sm text-gray-600">
              📝 <strong>Note:</strong> This is a demo environment. No real money will be charged.
            </p>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

const FilterControls = ({ onFilterChange, onSearchChange }) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [priceRange, setPriceRange] = useState('all');

  const handleSearchChange = (value) => {
    setSearchTerm(value);
    onSearchChange(value);
  };

  const handleCategoryChange = (value) => {
    setSelectedCategory(value);
    onFilterChange({ category: value, priceRange });
  };

  const handlePriceChange = (value) => {
    setPriceRange(value);
    onFilterChange({ category: selectedCategory, priceRange: value });
  };

  return (
    <div className="bg-white/80 backdrop-blur p-6 rounded-xl shadow-lg mb-8" data-testid="filter-controls">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <Label htmlFor="search">🔍 Search</Label>
          <Input
            id="search"
            placeholder="Search products & events..."
            value={searchTerm}
            onChange={(e) => handleSearchChange(e.target.value)}
            data-testid="search-input"
          />
        </div>
        
        <div>
          <Label htmlFor="category">📂 Category</Label>
          <Select value={selectedCategory} onValueChange={handleCategoryChange}>
            <SelectTrigger data-testid="category-filter">
              <SelectValue placeholder="All Categories" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Categories</SelectItem>
              <SelectItem value="Electronics">Electronics</SelectItem>
              <SelectItem value="Office">Office</SelectItem>
              <SelectItem value="Technology">Technology</SelectItem>
              <SelectItem value="Business">Business</SelectItem>
              <SelectItem value="Workshop">Workshop</SelectItem>
            </SelectContent>
          </Select>
        </div>
        
        <div>
          <Label htmlFor="price">💰 Price Range</Label>
          <Select value={priceRange} onValueChange={handlePriceChange}>
            <SelectTrigger data-testid="price-filter">
              <SelectValue placeholder="All Prices" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Prices</SelectItem>
              <SelectItem value="0-100">$0 - $100</SelectItem>
              <SelectItem value="100-300">$100 - $300</SelectItem>
              <SelectItem value="300-500">$300 - $500</SelectItem>
              <SelectItem value="500+">$500+</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  );
};

const EventCard = ({ event, onBook, user }) => {
  const eventDate = new Date(event.event_date);
  const isUpcoming = eventDate > new Date();
  const spotsLeft = event.max_attendees - event.current_attendees;
  const isSoldOut = spotsLeft <= 0;
  
  return (
    <Card className="group hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 bg-white/90 backdrop-blur" data-testid={`event-card-${event.id}`}>
      <CardHeader className="p-0">
        <div className="relative overflow-hidden rounded-t-lg">
          <img 
            src={event.image_url} 
            alt={event.title}
            className="w-full h-48 object-cover group-hover:scale-105 transition-transform duration-300"
            data-testid={`event-image-${event.id}`}
          />
          <div className="absolute top-2 right-2">
            <Badge className="bg-teal-500" data-testid={`event-category-${event.id}`}>
              {event.category}
            </Badge>
          </div>
          {!isUpcoming && (
            <div className="absolute inset-0 bg-black/50 flex items-center justify-center">
              <Badge variant="destructive">Event Ended</Badge>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent className="p-6">
        <CardTitle className="text-lg mb-2" data-testid={`event-title-${event.id}`}>
          {event.title}
        </CardTitle>
        <p className="text-gray-600 text-sm mb-3 line-clamp-2" data-testid={`event-description-${event.id}`}>
          {event.description}
        </p>
        
        <div className="text-sm text-gray-500 mb-4 space-y-2">
          <div className="flex items-center gap-2" data-testid={`event-date-${event.id}`}>
            <span className="text-emerald-600">📅</span>
            <span>{eventDate.toLocaleDateString()} at {eventDate.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
          </div>
          <div className="flex items-center gap-2" data-testid={`event-location-${event.id}`}>
            <span className="text-emerald-600">📍</span>
            <span>{event.location}</span>
          </div>
          <div className="flex items-center gap-2" data-testid={`event-attendees-${event.id}`}>
            <span className="text-emerald-600">👥</span>
            <span>{event.current_attendees} going • {spotsLeft} spots left</span>
          </div>
        </div>
        
        {spotsLeft <= 10 && spotsLeft > 0 && (
          <Badge variant="destructive" className="mb-3">Only {spotsLeft} spots left!</Badge>
        )}
        
        <div className="flex items-center justify-between">
          <div className="text-left">
            <span className="text-2xl font-bold text-teal-600" data-testid={`event-price-${event.id}`}>
              ${event.ticket_price}
            </span>
            <p className="text-xs text-gray-500">per ticket</p>
          </div>
          <Button 
            onClick={() => onBook(event.id, 'event')}
            className="bg-teal-600 hover:bg-teal-700"
            disabled={isSoldOut || !isUpcoming || !user}
            data-testid={`book-event-${event.id}`}
          >
            {!user ? 'Login to Book' : isSoldOut ? 'Sold Out' : !isUpcoming ? 'Event Ended' : 'Book Ticket'}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};

const ProductCard = ({ product, onAddToCart, user }) => {
  const isInStock = product.stock_quantity > 0;
  const isLowStock = product.stock_quantity <= 5 && product.stock_quantity > 0;
  
  return (
    <Card className="group hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 bg-white/90 backdrop-blur" data-testid={`product-card-${product.id}`}>
      <CardHeader className="p-0">
        <div className="relative overflow-hidden rounded-t-lg">
          <img 
            src={product.image_url} 
            alt={product.name}
            className="w-full h-48 object-cover group-hover:scale-105 transition-transform duration-300"
            data-testid={`product-image-${product.id}`}
          />
          <div className="absolute top-2 right-2">
            <Badge className="bg-emerald-500" data-testid={`product-category-${product.id}`}>
              {product.category}
            </Badge>
          </div>
          {!isInStock && (
            <div className="absolute inset-0 bg-black/50 flex items-center justify-center">
              <Badge variant="destructive">Out of Stock</Badge>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent className="p-6">
        <CardTitle className="text-lg mb-2" data-testid={`product-name-${product.id}`}>
          {product.name}
        </CardTitle>
        <p className="text-gray-600 text-sm mb-3 line-clamp-2" data-testid={`product-description-${product.id}`}>
          {product.description}
        </p>
        
        {isLowStock && (
          <Badge variant="destructive" className="mb-3">Only {product.stock_quantity} left!</Badge>
        )}
        
        <div className="flex items-center justify-between">
          <div className="text-left">
            <span className="text-2xl font-bold text-emerald-600" data-testid={`product-price-${product.id}`}>
              ${product.price}
            </span>
            <p className="text-xs text-gray-500">{product.stock_quantity} in stock</p>
          </div>
          <Button 
            onClick={() => onAddToCart(product.id, 'product')}
            className="bg-emerald-600 hover:bg-emerald-700"
            disabled={!isInStock || !user}
            data-testid={`add-product-to-cart-${product.id}`}
          >
            {!user ? 'Login to Buy' : !isInStock ? 'Out of Stock' : 'Add to Cart'}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};

const HomePage = () => {
  const { user } = useAuth();
  const { fetchCartItems } = useCart();
  const [products, setProducts] = useState([]);
  const [events, setEvents] = useState([]);
  const [filteredProducts, setFilteredProducts] = useState([]);
  const [filteredEvents, setFilteredEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState({ category: 'all', priceRange: 'all' });

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    applyFilters();
  }, [products, events, searchTerm, filters]);

  const fetchData = async () => {
    try {
      const [productsResponse, eventsResponse] = await Promise.all([
        axios.get(`${API}/products`),
        axios.get(`${API}/events`)
      ]);
      
      setProducts(productsResponse.data);
      setEvents(eventsResponse.data);
    } catch (error) {
      console.error('Error fetching data:', error);
      toast.error('Failed to load marketplace data');
    } finally {
      setLoading(false);
    }
  };

  const applyFilters = () => {
    let filteredProds = products;
    let filteredEvts = events;

    // Apply search filter
    if (searchTerm) {
      filteredProds = filteredProds.filter(p => 
        p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        p.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
        p.category.toLowerCase().includes(searchTerm.toLowerCase())
      );
      filteredEvts = filteredEvts.filter(e => 
        e.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        e.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
        e.category.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply category filter
    if (filters.category !== 'all') {
      filteredProds = filteredProds.filter(p => p.category === filters.category);
      filteredEvts = filteredEvts.filter(e => e.category === filters.category);
    }

    // Apply price filter
    if (filters.priceRange !== 'all') {
      const [min, max] = filters.priceRange === '500+' ? [500, Infinity] : filters.priceRange.split('-').map(Number);
      filteredProds = filteredProds.filter(p => p.price >= min && (max === undefined || p.price <= max));
      filteredEvts = filteredEvts.filter(e => e.ticket_price >= min && (max === undefined || e.ticket_price <= max));
    }

    setFilteredProducts(filteredProds);
    setFilteredEvents(filteredEvts);
  };

  const addToCart = async (itemId, itemType) => {
    if (!user) {
      toast.error('Please login to add items to cart');
      return;
    }

    try {
      await axios.post(`${API}/cart/add`, {
        product_id: itemType === 'product' ? itemId : null,
        event_id: itemType === 'event' ? itemId : null,
        item_type: itemType,
        quantity: 1
      });
      
      toast.success('Item added to cart!');
      // Refresh cart items to update UI
      await fetchCartItems();
    } catch (error) {
      console.error('Error adding to cart:', error);
      toast.error('Failed to add item to cart');
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center min-h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-white to-teal-50">
      {/* Hero Section */}
      <section className="relative py-20 px-4 text-center overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-r from-emerald-600/10 to-teal-600/10"></div>
        <div className="relative z-10 container mx-auto">
          <div className="max-w-4xl mx-auto">
            <h1 className="text-5xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-emerald-600 via-teal-600 to-emerald-800 bg-clip-text text-transparent leading-tight" data-testid="hero-title">
              Shop & Meet Pro
            </h1>
            <p className="text-xl md:text-2xl text-gray-700 mb-8 leading-relaxed" data-testid="hero-subtitle">
              Advanced marketplace inspired by gtickets & Meetup - Connect, Shop, Experience
            </p>
            <div className="flex justify-center mb-12">
              <img 
                src="https://images.unsplash.com/photo-1654010178325-1aac33b42833" 
                alt="Modern Marketplace" 
                className="rounded-2xl shadow-2xl max-w-md w-full h-64 object-cover"
                data-testid="hero-image"
              />
            </div>
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
              <Button 
                size="lg" 
                className="bg-emerald-600 hover:bg-emerald-700 text-lg px-8 py-3"
                onClick={() => document.getElementById('marketplace').scrollIntoView({ behavior: 'smooth' })}
                data-testid="explore-marketplace-btn"
              >
                🛒 Explore Marketplace
              </Button>
              <Button 
                size="lg" 
                variant="outline" 
                className="border-emerald-600 text-emerald-600 hover:bg-emerald-50 text-lg px-8 py-3"
                onClick={() => document.getElementById('events').scrollIntoView({ behavior: 'smooth' })}
                data-testid="browse-events-btn"
              >
                📅 Browse Events
              </Button>
              <DemoPaymentInstructions />
            </div>
          </div>
        </div>
      </section>

      {/* Marketplace Section */}
      <section id="marketplace" className="py-16 px-4" data-testid="marketplace-section">
        <div className="container mx-auto">
          <div className="text-center mb-8">
            <h2 className="text-4xl font-bold text-gray-900 mb-4" data-testid="marketplace-title">
              🔥 Discover Amazing Finds
            </h2>
            <p className="text-gray-600 mb-8">Filter, search, and find exactly what you're looking for</p>
          </div>
          
          <FilterControls 
            onFilterChange={setFilters}
            onSearchChange={setSearchTerm}
          />
          
          <Tabs defaultValue="products" className="w-full">
            <TabsList className="grid w-full max-w-md mx-auto grid-cols-2 mb-8">
              <TabsTrigger value="products" data-testid="products-tab">
                Products ({filteredProducts.length})
              </TabsTrigger>
              <TabsTrigger value="events" data-testid="events-tab">
                Events ({filteredEvents.length})
              </TabsTrigger>
            </TabsList>
            
            <TabsContent value="products" className="space-y-6">
              {filteredProducts.length === 0 ? (
                <div className="text-center py-12">
                  <p className="text-gray-500 text-lg">No products found matching your criteria</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {filteredProducts.map(product => (
                    <ProductCard 
                      key={product.id} 
                      product={product} 
                      onAddToCart={addToCart}
                      user={user}
                    />
                  ))}
                </div>
              )}
            </TabsContent>
            
            <TabsContent value="events" className="space-y-6">
              {filteredEvents.length === 0 ? (
                <div className="text-center py-12">
                  <p className="text-gray-500 text-lg">No events found matching your criteria</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" id="events">
                  {filteredEvents.map(event => (
                    <EventCard 
                      key={event.id} 
                      event={event} 
                      onBook={addToCart}
                      user={user}
                    />
                  ))}
                </div>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </section>

      {/* Enhanced Features Section */}
      <section className="py-16 px-4 bg-gradient-to-r from-emerald-100 to-teal-100">
        <div className="container mx-auto text-center">
          <h2 className="text-4xl font-bold text-gray-900 mb-4" data-testid="features-title">
            🚀 Why Choose QuickMeetups Pro?
          </h2>
          <p className="text-gray-600 mb-12">Inspired by the best features of gtickets and Meetup</p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            <div className="bg-white/80 backdrop-blur rounded-xl p-6 shadow-lg" data-testid="feature-1">
              <div className="text-4xl mb-4">🔍</div>
              <h3 className="text-xl font-semibold mb-2">Smart Search</h3>
              <p className="text-gray-600">Advanced filtering and search like gtickets for finding perfect events</p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-xl p-6 shadow-lg" data-testid="feature-2">
              <div className="text-4xl mb-4">🎫</div>
              <h3 className="text-xl font-semibold mb-2">Event Management</h3>
              <p className="text-gray-600">Professional ticketing system with real-time availability</p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-xl p-6 shadow-lg" data-testid="feature-3">
              <div className="text-4xl mb-4">👥</div>
              <h3 className="text-xl font-semibold mb-2">Community Building</h3>
              <p className="text-gray-600">Connect and network like Meetup with enhanced social features</p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-xl p-6 shadow-lg" data-testid="feature-4">
              <div className="text-4xl mb-4">💳</div>
              <h3 className="text-xl font-semibold mb-2">Secure Payments</h3>
              <p className="text-gray-600">Professional Stripe integration with demo mode for testing</p>
            </div>
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="py-16 px-4 bg-white/50">
        <div className="container mx-auto">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
            <div data-testid="stat-products">
              <div className="text-3xl font-bold text-emerald-600">{products.length}+</div>
              <div className="text-gray-600">Products Available</div>
            </div>
            <div data-testid="stat-events">
              <div className="text-3xl font-bold text-teal-600">{events.length}+</div>
              <div className="text-gray-600">Events Listed</div>
            </div>
            <div data-testid="stat-categories">
              <div className="text-3xl font-bold text-emerald-600">5+</div>
              <div className="text-gray-600">Categories</div>
            </div>
            <div data-testid="stat-features">
              <div className="text-3xl font-bold text-teal-600">100%</div>
              <div className="text-gray-600">Secure & Tested</div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-white py-12 px-4">
        <div className="container mx-auto text-center">
          <h3 className="text-2xl font-bold mb-4" data-testid="footer-logo">
            QuickMeetups Pro
          </h3>
          <p className="text-gray-400 mb-6">Advanced marketplace combining the best of gtickets & Meetup</p>
          <div className="flex justify-center space-x-6 text-sm">
            <a href="#" className="hover:text-emerald-400 transition-colors">About</a>
            <a href="#" className="hover:text-emerald-400 transition-colors">Contact</a>
            <a href="#" className="hover:text-emerald-400 transition-colors">Terms</a>
            <a href="#" className="hover:text-emerald-400 transition-colors">Privacy</a>
            <a href="#" className="hover:text-emerald-400 transition-colors">Demo Guide</a>
          </div>
        </div>
      </footer>
    </div>
  );
};

const SuccessPage = () => {
  const [paymentStatus, setPaymentStatus] = useState('checking');
  const [sessionId, setSessionId] = useState(null);

  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const sessionIdParam = urlParams.get('session_id');
    
    if (sessionIdParam) {
      setSessionId(sessionIdParam);
      pollPaymentStatus(sessionIdParam);
    } else {
      setPaymentStatus('error');
    }
  }, []);

  const pollPaymentStatus = async (sessionId, attempts = 0) => {
    const maxAttempts = 10;
    const pollInterval = 2000;

    if (attempts >= maxAttempts) {
      setPaymentStatus('timeout');
      return;
    }

    try {
      const response = await axios.get(`${API}/checkout/status/${sessionId}`);
      const { payment_status, status } = response.data;
      
      if (payment_status === 'paid') {
        setPaymentStatus('success');
        return;
      } else if (status === 'expired') {
        setPaymentStatus('expired');
        return;
      }

      setTimeout(() => pollPaymentStatus(sessionId, attempts + 1), pollInterval);
    } catch (error) {
      console.error('Error checking payment status:', error);
      setPaymentStatus('error');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 to-teal-50 flex items-center justify-center px-4">
      <Card className="max-w-md w-full text-center" data-testid="payment-status-card">
        <CardContent className="p-8">
          {paymentStatus === 'checking' && (
            <div data-testid="payment-checking">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-600 mx-auto mb-4"></div>
              <h2 className="text-xl font-semibold mb-2">Processing Payment...</h2>
              <p className="text-gray-600">Please wait while we confirm your payment.</p>
            </div>
          )}
          
          {paymentStatus === 'success' && (
            <div data-testid="payment-success">
              <div className="text-6xl mb-4">✅</div>
              <h2 className="text-2xl font-bold text-emerald-600 mb-2">Payment Successful!</h2>
              <p className="text-gray-600 mb-6">Thank you for your purchase. You'll receive a confirmation email shortly.</p>
              <div className="bg-green-50 p-4 rounded-lg mb-6">
                <p className="text-sm text-green-800">
                  🧪 <strong>Demo Mode:</strong> This was a test transaction. No real money was charged.
                </p>
              </div>
              <Button 
                onClick={() => window.location.href = '/'}
                className="bg-emerald-600 hover:bg-emerald-700"
                data-testid="return-home-btn"
              >
                Return to Marketplace
              </Button>
            </div>
          )}
          
          {(paymentStatus === 'error' || paymentStatus === 'expired' || paymentStatus === 'timeout') && (
            <div data-testid="payment-error">
              <div className="text-6xl mb-4">❌</div>
              <h2 className="text-2xl font-bold text-red-600 mb-2">Payment Failed</h2>
              <p className="text-gray-600 mb-6">
                {paymentStatus === 'timeout' 
                  ? 'Payment verification timed out. Please check your email for confirmation.' 
                  : 'There was an issue processing your payment. Please try again.'}
              </p>
              <Button 
                onClick={() => window.location.href = '/'}
                variant="outline"
                data-testid="retry-payment-btn"
              >
                Return to Marketplace
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <BrowserRouter>
          <div className="App">
            <Header />
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/success" element={<SuccessPage />} />
              <Route path="*" element={<Navigate to="/" />} />
            </Routes>
            <Toaster position="top-right" />
          </div>
        </BrowserRouter>
      </CartProvider>
    </AuthProvider>
  );
}

export default App;
