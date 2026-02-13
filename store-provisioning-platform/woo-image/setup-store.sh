#!/bin/bash
set -e

WP_PATH="--allow-root --path=/opt/bitnami/wordpress"
LOCK_FILE="/opt/bitnami/wordpress/.store_initialized"

if [ -f "$LOCK_FILE" ]; then
    echo "Store already initialized. Skipping..."
    exit 0
fi

echo "Waiting for WordPress core install..."

until wp core is-installed $WP_PATH; do
    echo "WordPress not ready yet..."
    sleep 5
done

echo "WordPress detected ✅"

PREFIX=$(wp db prefix $WP_PATH)

echo "Installing WooCommerce..."
wp plugin install woocommerce --activate $WP_PATH

echo "Waiting for WooCommerce tables..."

until wp db query "SHOW TABLES LIKE '${PREFIX}woocommerce_order_items';" $WP_PATH | grep woocommerce_order_items; do
    sleep 5
done

echo "WooCommerce ready ✅"

echo "Installing Storefront..."
wp theme install storefront --activate $WP_PATH

echo "Setting permalinks..."
wp rewrite structure '/%postname%/' $WP_PATH

echo "Cleaning default content..."
wp post delete 1 --force $WP_PATH || true
wp post delete 2 --force $WP_PATH || true

echo "Setting homepage..."
SHOP_PAGE_ID=$(wp post list --post_type=page --name=shop --field=ID $WP_PATH)
wp option update show_on_front 'page' $WP_PATH
wp option update page_on_front $SHOP_PAGE_ID $WP_PATH

echo "Skipping Woo wizard..."
wp option update woocommerce_onboarding_profile '{"completed":true}' --format=json $WP_PATH
wp option update woocommerce_task_list_hidden "yes" $WP_PATH || true

echo "Enable COD..."
wp option update woocommerce_cod_settings '{"enabled":"yes"}' --format=json $WP_PATH

PRODUCT_COUNT=$(wp post list --post_type=product --format=count $WP_PATH)

if [ "$PRODUCT_COUNT" -eq 0 ]; then

    echo "Creating demo products with images..."

    IMAGE_URLS=(
        "https://picsum.photos/600/600?random=1"
        "https://picsum.photos/600/600?random=2"
        "https://picsum.photos/600/600?random=3"
        "https://picsum.photos/600/600?random=4"
    )

    for i in {1..4}; do

        INDEX=$((i-1))
        IMAGE_URL=${IMAGE_URLS[$INDEX]}

        echo "Creating Product $i..."

        PRODUCT_ID=$(wp post create \
            --post_type=product \
            --post_title="Demo Product $i" \
            --post_status=publish \
            --porcelain $WP_PATH)

        wp post meta update $PRODUCT_ID _regular_price "10$i" $WP_PATH
        wp post meta update $PRODUCT_ID _price "10$i" $WP_PATH
        wp post meta update $PRODUCT_ID _virtual "yes" $WP_PATH

        echo "Downloading image..."
        curl -L "$IMAGE_URL" -o /tmp/product_$i.jpg

        echo "Attaching image..."
        wp media import /tmp/product_$i.jpg \
            --post_id=$PRODUCT_ID \
            --featured_image \
            $WP_PATH || echo "Image import failed, continuing..."

    done
else
    echo "Products already exist. Skipping demo creation."
fi

touch $LOCK_FILE

echo "⭐ GOLDEN STORE READY ⭐"
