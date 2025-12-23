#!/usr/bin/env python3
"""
View database contents in table format

Quick utility to inspect database state during development and testing
"""

import sys
import os
from typing import List, Dict, Any

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from src.db.connection import get_db_session
from src.db.models import Order, OrderItem, Inventory, OrderChangeAudit, OrderStatus

# Load environment variables
load_dotenv()

console = Console()


def create_orders_table(orders: List[Order]) -> Table:
    """Create a rich table for orders"""
    table = Table(title="Orders", box=box.ROUNDED, show_header=True, header_style="bold magenta")
    
    table.add_column("ID", style="cyan", justify="center")
    table.add_column("Company", style="green", justify="center")
    table.add_column("Status", style="yellow")
    table.add_column("Items", style="blue", justify="right")
    table.add_column("Created At", style="dim")
    
    for order in orders:
        # Color code status
        status_str = order.status.value
        if order.status == OrderStatus.CREATED:
            status_style = "green"
        elif order.status == OrderStatus.APPROVED:
            status_style = "cyan"
        elif order.status == OrderStatus.IN_PRODUCTION:
            status_style = "yellow"
        elif order.status == OrderStatus.SHIPPED:
            status_style = "blue"
        elif order.status == OrderStatus.CANCELLED:
            status_style = "red"
        else:
            status_style = "white"
        
        table.add_row(
            str(order.id),
            str(order.company_id),
            f"[{status_style}]{status_str}[/{status_style}]",
            str(len(order.items)),
            order.created_at.strftime("%Y-%m-%d %H:%M:%S")
        )
    
    return table


def create_order_items_table(order_items: List[OrderItem]) -> Table:
    """Create a rich table for order items"""
    table = Table(title="Order Items", box=box.ROUNDED, show_header=True, header_style="bold magenta")
    
    table.add_column("ID", style="cyan", justify="center")
    table.add_column("Order ID", style="green", justify="center")
    table.add_column("Product", style="yellow")
    table.add_column("Size", style="blue", justify="center")
    table.add_column("Qty", style="magenta", justify="right")
    
    for item in order_items:
        table.add_row(
            str(item.id),
            str(item.order_id),
            item.product,
            item.size,
            str(item.quantity)
        )
    
    return table


def create_inventory_table(inventory_items: List[Inventory]) -> Table:
    """Create a rich table for inventory"""
    table = Table(title="Inventory", box=box.ROUNDED, show_header=True, header_style="bold magenta")
    
    table.add_column("ID", style="cyan", justify="center")
    table.add_column("Product", style="yellow")
    table.add_column("Size", style="blue", justify="center")
    table.add_column("Available", style="green", justify="right")
    table.add_column("Next Restock", style="dim")
    
    for item in inventory_items:
        # Color code availability
        if item.available_quantity <= 0:
            avail_style = "red"
        elif item.available_quantity < 10:
            avail_style = "yellow"
        else:
            avail_style = "green"
        
        restock_str = item.next_restock.strftime("%Y-%m-%d") if item.next_restock else "N/A"
        
        table.add_row(
            str(item.id),
            item.product,
            item.size,
            f"[{avail_style}]{item.available_quantity}[/{avail_style}]",
            restock_str
        )
    
    return table


def view_database(table_filter: str = None):
    """View all database contents"""
    try:
        with get_db_session() as db:
            console.print("\n")
            console.print(Panel.fit(
                "[bold cyan]Database Contents[/bold cyan]",
                border_style="cyan"
            ))
            console.print("\n")
            
            # Orders
            if not table_filter or table_filter == "orders":
                orders = db.query(Order).order_by(Order.id).all()
                console.print(create_orders_table(orders))
                console.print("\n")
            
            # Order Items
            if not table_filter or table_filter == "order_items":
                order_items = db.query(OrderItem).order_by(OrderItem.order_id, OrderItem.id).all()
                console.print(create_order_items_table(order_items))
                console.print("\n")
            
            # Inventory
            if not table_filter or table_filter == "inventory":
                inventory_items = db.query(Inventory).order_by(Inventory.product, Inventory.size).all()
                console.print(create_inventory_table(inventory_items))
                console.print("\n")
            
            # Summary
            if not table_filter:
                summary = Table(box=box.SIMPLE, show_header=False)
                summary.add_column("Metric", style="cyan")
                summary.add_column("Count", style="green", justify="right")
                
                summary.add_row("Orders", str(len(orders)))
                summary.add_row("Order Items", str(len(order_items)))
                summary.add_row("Inventory Items", str(len(inventory_items)))
                
                console.print(Panel(summary, title="[bold]Summary[/bold]", border_style="green"))
                console.print("\n")
            
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    # Parse command line arguments
    table_filter = None
    if len(sys.argv) > 1:
        table_filter = sys.argv[1].lower()
        valid_tables = ["orders", "order_items", "inventory"]
        if table_filter not in valid_tables:
            console.print(f"[bold red]Error:[/bold red] Invalid table name. Valid options: {', '.join(valid_tables)}")
            sys.exit(1)
    
    view_database(table_filter)

